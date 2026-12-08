#!/usr/bin/env python3
"""Find the worst PatchIR diff samples from evaluate_patchir_v2.py details.csv.

Creates a top-N CSV, source-path manifest, and an executable batch shell
script. With --run, reruns `python -m patchir function-diff` for O0/O1/O2/O3,
saving ALL generated diffs under --output-dir (never under --samples-dir).

Stdlib only; Python >= 3.9 recommended.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

LEVELS = (0, 1, 2, 3)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
HUNK_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@")
HEADER_BEFORE_RE = re.compile(r"^---(?:\s|$)")
HEADER_AFTER_RE = re.compile(r"^\+\+\+(?:\s|$)")
HASH_RE = re.compile(r"^[0-9a-fA-F]+$")


def parse_args():
    ap = argparse.ArgumentParser(description="筛选修改行最多的 PatchIR 样本，并可批量重跑保存 Diff")
    ap.add_argument("--details", type=Path, required=True, help="上一轮评测输出的 details.csv")
    ap.add_argument("--samples-dir", type=Path, required=True, help="原始样本 hash 子目录的根目录")
    ap.add_argument("--output-dir", type=Path, required=True, help="独立输出目录，不能位于原始 samples 下")
    ap.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parent, help="PatchIR 根目录（默认脚本所在项目目录）")
    ap.add_argument("--top", type=int, default=10, help="前 N 个不同 hash 样本（默认 10）")
    ap.add_argument("--rank-by", choices=("max", "sum", "mean", "o0", "o1", "o2", "o3"),
                    default="max", help="按什么排序：max=各级最大修改行数（默认）；o3=仅 O3")
    ap.add_argument("--levels", nargs="+", type=int, choices=LEVELS, default=list(LEVELS),
                    help="重新运行的级别，默认 0 1 2 3")
    ap.add_argument("--run", action="store_true", help="立即批量执行并保存所有 Diff；不指定则仅生成列表/脚本")
    ap.add_argument("--jobs", type=int, default=4, help="并发数，默认 4")
    ap.add_argument("--timeout", type=float, default=300, help="每个 PatchIR 子进程超时秒数")
    ap.add_argument("--python", default=sys.executable, help="调用 patchir 的 Python 解释器")
    return ap.parse_args()


def within(candidate: Path, directory: Path) -> bool:
    try:
        candidate.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def parse_nonnegative_int(value: str) -> int:
    x = float(value)
    if not x.is_integer() or x < 0 or x == float("inf"):
        raise ValueError(f"不是非负整数: {value}")
    return int(x)


def load_details(path: Path, samples_dir: Path):
    grouped = {}
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        needed = {"sample", "opt", "status", "added", "deleted", "changed_lines"}
        if not needed.issubset(reader.fieldnames or []):
            raise ValueError(f"details.csv 缺少字段: {sorted(needed - set(reader.fieldnames or []))}")
        for row_no, row in enumerate(reader, 2):
            sample = (row.get("sample") or "").strip()
            opt = (row.get("opt") or "").upper().strip()
            if not HASH_RE.fullmatch(sample) or opt not in ("O0", "O1", "O2", "O3"):
                continue
            if row.get("status", "").strip() != "ok":
                continue
            try:
                a = parse_nonnegative_int(row["added"])
                d = parse_nonnegative_int(row["deleted"])
                n = parse_nonnegative_int(row["changed_lines"])
                if n != a + d:
                    raise ValueError(f"changed_lines != added + deleted at line {row_no}")
            except (ValueError, TypeError) as exc:
                raise ValueError(f"details.csv 第 {row_no} 行计数错误: {exc}") from exc
            dpath = samples_dir / sample
            if not dpath.is_dir() or not within(dpath, samples_dir):
                continue
            # Keep the same baseline sample-validity definition as evaluate_patchir_v2.py.
            if not (dpath / "before_clang_o3.ll").is_file() or not (dpath / "after_clang_o3.ll").is_file():
                continue
            item = grouped.setdefault(sample, {"sample": sample, "sample_dir": dpath, "levels": {}})
            if opt in item["levels"]:
                raise ValueError(f"details.csv 有重复记录: {sample} {opt}")
            item["levels"][opt] = {"added": a, "deleted": d, "changed": n}
    return list(grouped.values())


def score(item, rank_by):
    levels = item["levels"]
    vals = [(lev, levels[lev]["changed"]) for lev in ("O0", "O1", "O2", "O3") if lev in levels]
    if not vals:
        return None
    peak = sorted(vals, key=lambda x: (-x[1], -int(x[0][1:])))[0]
    if rank_by.startswith("o"):
        lev = rank_by.upper()
        if lev not in levels:
            return None
        val = levels[lev]["changed"]
    elif rank_by == "max":
        val = peak[1]
    else:
        # Fair comparison: require all four optimization levels for sum / mean.
        if len(vals) != 4:
            return None
        val = sum(x for _, x in vals)
        if rank_by == "mean":
            val /= 4
    item["rank_value"] = val
    item["peak_level"] = peak[0]
    item["peak_changed"] = peak[1]
    return val


def count_patchir_diff(path: Path):
    lines = [ANSI_RE.sub("", l) for l in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    if not any(l.strip() for l in lines):
        return 0, 0, "empty"
    has_hunk = any(HUNK_RE.match(l) for l in lines)
    has_headers = any(HEADER_BEFORE_RE.match(l) for l in lines) and any(HEADER_AFTER_RE.match(l) for l in lines)
    in_hunk = not has_hunk
    added = deleted = 0
    for line in lines:
        if HUNK_RE.match(line):
            in_hunk = True
            continue
        if line.startswith("diff --git "):
            in_hunk = not has_hunk
            continue
        if not in_hunk or HEADER_BEFORE_RE.match(line) or HEADER_AFTER_RE.match(line):
            continue
        if line.startswith("+"):
            added += 1
        elif line.startswith("-"):
            deleted += 1
    if added or deleted:
        return added, deleted, "unified" if has_hunk else "headerless"
    if has_hunk:
        return 0, 0, "unified_no_changes"
    if has_headers:
        return 0, 0, "headers_only"
    raise ValueError("非空输出不包含可识别的 +/- 修改标记或标准 diff 文件头")


def get_git_revision(root: Path):
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                           capture_output=True, text=True, timeout=5)
        rev = r.stdout.strip() if r.returncode == 0 else None
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=root,
                               capture_output=True, text=True, timeout=10)
        return {"commit": rev, "dirty_worktree": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty_worktree": None}


def csv_write(path: Path, fields, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def paths(item, lev: int, out: Path):
    directory = item["sample_dir"]
    target = out / "diffs" / item["sample"] / f"o{lev}.diff"
    return directory / f"before_clang_o{lev}.ll", directory / f"after_clang_o{lev}.ll", target


def create_commands(items, selected_levels, output_dir, project_root, python):
    script = output_dir / "rerun_top10.sh"
    shell = ["#!/usr/bin/env bash", "set -uo pipefail", "", "# 自动生成；结果仅写入独立输出目录", f"cd {shlex.quote(str(project_root))}", "failures=0", ""]
    for item in items:
        shell.append(f"# sample={item['sample']}; max={item['peak_level']}:{item['peak_changed']}")
        for lev in selected_levels:
            before, after, target = paths(item, lev, output_dir)
            if not before.is_file() or not after.is_file():
                shell.append(f"# O{lev} input pair missing for {item['sample']}; skipped")
                continue
            shell.append("mkdir -p " + shlex.quote(str(target.parent)))
            cmd = [python, "-m", "patchir", "function-diff", str(before), str(after), "-o", str(target)]
            shell.append("if " + shlex.join(cmd) + "; then")
            shell.append("  echo " + shlex.quote(f"[OK] {item['sample']} O{lev} -> {target}"))
            shell.append("else")
            shell.append("  echo " + shlex.quote(f"[FAILED] {item['sample']} O{lev}") + " >&2")
            shell.append("  failures=$((failures + 1))")
            shell.append("fi")
        shell.append("")
    shell += ["echo \"Batch complete. Failures: $failures\"", "test \"$failures\" -eq 0", ""]
    script.write_text("\n".join(shell), encoding="utf-8")
    script.chmod(0o755)
    return script


def rerun_one(item, lev, args):
    before, after, target = paths(item, lev, args.output_dir)
    old = item["levels"].get(f"O{lev}", {}).get("changed", "")
    result = {
        "sample": item["sample"], "opt": f"O{lev}", "old_changed": old,
        "status": "failed", "added": "", "deleted": "", "changed_lines": "",
        "new_minus_old": "", "seconds": "", "diff_format": "",
        "diff_path": str(target), "error": "",
    }
    if not before.is_file() or not after.is_file():
        result.update(status="missing_input", error="缺少 before/after LLVM IR 文件")
        return result
    target.parent.mkdir(parents=True, exist_ok=True)
    cmd = [args.python, "-m", "patchir", "function-diff", str(before), str(after), "-o", str(target)]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(args.project_root) + os.pathsep + env.get("PYTHONPATH", "")
    started = time.perf_counter()
    try:
        run = subprocess.run(cmd, cwd=args.project_root, env=env, capture_output=True,
                             text=True, errors="replace", timeout=args.timeout)
        if run.stdout.strip():
            target.with_suffix(".stdout.log").write_text(run.stdout, encoding="utf-8")
        if run.stderr.strip():
            target.with_suffix(".stderr.log").write_text(run.stderr, encoding="utf-8")
        if run.returncode != 0:
            result.update(status="patchir_exit", error=f"exit={run.returncode}: {(run.stderr or run.stdout)[-800:]}")
        elif not target.is_file():
            result.update(status="missing_diff", error="PatchIR 返回成功但没有生成 -o 指定文件")
        else:
            try:
                a, d, fmt = count_patchir_diff(target)
                n = a + d
                result.update(status="ok", added=a, deleted=d, changed_lines=n,
                              new_minus_old=n - old if isinstance(old, int) else "", diff_format=fmt)
            except Exception as e:
                result.update(status="diff_parse", error=f"{type(e).__name__}: {e}")
    except subprocess.TimeoutExpired:
        result.update(status="timeout", error=f"超过 {args.timeout:g} 秒")
    except Exception as e:
        result.update(status="exception", error=f"{type(e).__name__}: {e}")
    result["seconds"] = round(time.perf_counter() - started, 3)
    return result


def main():
    args = parse_args()
    args.details = args.details.expanduser().resolve()
    args.samples_dir = args.samples_dir.expanduser().resolve()
    args.output_dir = args.output_dir.expanduser().resolve()
    args.project_root = args.project_root.expanduser().resolve()
    args.levels = sorted(set(args.levels))
    if args.top < 1 or args.jobs < 1 or args.timeout <= 0:
        raise SystemExit("--top >= 1、--jobs >= 1、--timeout > 0")
    if not args.details.is_file() or not args.samples_dir.is_dir() or not args.project_root.is_dir():
        raise SystemExit("请检查 --details、--samples-dir、--project-root 是否存在")
    if within(args.output_dir, args.samples_dir):
        raise SystemExit("禁止把 --output-dir 放在样本 samples 目录内")
    if within(args.details, args.output_dir):
        raise SystemExit("--details 不能放在 --output-dir 下，避免清理/覆盖造成混淆")

    cases = load_details(args.details, args.samples_dir)
    eligible = [x for x in cases if score(x, args.rank_by) is not None]
    eligible.sort(key=lambda x: (-x["rank_value"], -x["peak_changed"], x["sample"]))
    selected = eligible[:args.top]
    if not selected:
        raise SystemExit("无可排序的成功样本；请检查 details.csv 内容和排序方式")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for rank, case in enumerate(selected, 1):
        row = {"rank": rank, "sample": case["sample"], "rank_by": args.rank_by,
               "score": case["rank_value"], "peak_level": case["peak_level"],
               "peak_changed": case["peak_changed"],
               "sample_dir": str(case["sample_dir"]),
               "before_c": str(case["sample_dir"] / "before.c"),
               "after_c": str(case["sample_dir"] / "after.c")}
        for opt in LEVELS:
            lv = case["levels"].get(f"O{opt}")
            for field in ("added", "deleted", "changed"):
                row[f"o{opt}_{field}"] = lv[field] if lv else ""
        rows.append(row)

    header = ["rank", "sample", "rank_by", "score", "peak_level", "peak_changed", "sample_dir", "before_c", "after_c"] + [f"o{x}_{y}" for x in LEVELS for y in ("added", "deleted", "changed")]
    top_csv = args.output_dir / "top10.csv"
    csv_write(top_csv, header, rows)
    (args.output_dir / "top10_paths.txt").write_text("\n".join(r["sample_dir"] for r in rows) + "\n", encoding="utf-8")
    commands = create_commands(selected, args.levels, args.output_dir, args.project_root, args.python)
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_details_csv": str(args.details), "samples_dir": str(args.samples_dir),
        "project_root": str(args.project_root), "rank_by": args.rank_by,
        "top_n": len(selected), "successful_samples_ranked": len(eligible),
        "rerun_levels": [f"O{x}" for x in args.levels],
        "patchir_git": get_git_revision(args.project_root),
        "samples": rows,
    }
    (args.output_dir / "top10_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n可排名样本: {len(eligible)} | 选取前 {len(selected)} | 排名依据: {args.rank_by}")
    print(f"{'排名':>4} {'hash':<22} {'最大级别':<8} {'最大修改':>8} {'O0':>8} {'O1':>8} {'O2':>8} {'O3':>8}")
    print("-" * 85)
    for row in rows:
        print(f"{row['rank']:>4} {row['sample']:<22} {row['peak_level']:<8} {row['peak_changed']:>8} "
              + " ".join(f"{str(row[f'o{i}_changed'] or '-'):>8}" for i in LEVELS))
        print(f"     路径: {row['sample_dir']}")
    print("\n输出清单:", top_csv)
    print("样本路径:", args.output_dir / "top10_paths.txt")
    print("批量命令:", commands)

    if not args.run:
        print("\n执行批量生成（保存所有 Diff）：bash " + shlex.quote(str(commands)))
        print("或在原命令上加 --run --jobs 4，可额外得到 rerun_results.csv。")
        return 0

    tasks = [(case, lev) for case in selected for lev in args.levels]
    completed = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        future_map = {pool.submit(rerun_one, case, lev, args): (case["sample"], lev) for case, lev in tasks}
        for future in as_completed(future_map):
            row = future.result()
            completed.append(row)
            print(f"[{len(completed)}/{len(tasks)}] {row['sample']} {row['opt']} "
                  f"{row['status']} added={row['added']} deleted={row['deleted']} "
                  f"total={row['changed_lines']}", flush=True)
    completed.sort(key=lambda x: (x["sample"], x["opt"]))
    csv_write(args.output_dir / "rerun_results.csv",
              ["sample", "opt", "old_changed", "status", "added", "deleted",
               "changed_lines", "new_minus_old", "seconds", "diff_format", "diff_path", "error"], completed)
    ok = sum(row["status"] == "ok" for row in completed)
    inconsistent = sum(row["status"] == "ok" and row["new_minus_old"] not in ("", 0) for row in completed)
    print(f"\n批量重跑结束：成功 {ok}/{len(completed)}；与旧版行数不同的结果 {inconsistent} 个")
    print("Diff 目录:", args.output_dir / "diffs")
    print("重跑统计:", args.output_dir / "rerun_results.csv")
    print("原始 samples 目录没有写入任何结果。")
    return 0 if ok == len(completed) else 1


if __name__ == "__main__":
    raise SystemExit(main())

