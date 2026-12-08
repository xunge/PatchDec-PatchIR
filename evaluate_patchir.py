#!/usr/bin/env python3
"""Batch-evaluate PatchIR +/- diff line counts for Clang O0–O3.

No generated PatchIR diff is written into an input sample directory.
Intermediate diff files live under a TemporaryDirectory and are deleted.
Only aggregate/diagnostic CSV and JSON files are retained.
"""

from __future__ import annotations

import argparse
import csv
import filecmp
import json
import math
import os
import re
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from typing import Any

LEVELS = (0, 1, 2, 3)
DETAIL_FIELDS = [
    "sample", "opt", "status", "added", "deleted", "changed_lines",
    "seconds", "input_ir_same", "diff_format", "error_type", "error",
]
SUMMARY_FIELDS = [
    "opt", "eligible_samples", "available_pairs", "attempted", "success",
    "failed", "missing_pairs", "success_rate", "added_sum", "deleted_sum",
    "changed_sum", "added_mean", "deleted_mean", "changed_mean",
    "changed_min", "changed_p50", "changed_p90", "changed_p99",
    "changed_max", "zero_diff", "zero_diff_rate", "suspicious_zero",
]


def argument_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="逐样本计算 PatchIR 在 Clang O0/O1/O2/O3 的增删行数，并汇总统计。"
    )
    p.add_argument("--samples-dir", required=True, type=Path,
                   help="含 hash 子目录的 samples 目录")
    p.add_argument("--output-dir", required=True, type=Path,
                   help="CSV/JSON 结果目录（不可位于 samples 内）")
    p.add_argument("--project-root", type=Path, default=Path.cwd(),
                   help="PatchIR 项目根目录，默认当前工作目录")
    p.add_argument("--python", default=sys.executable,
                   help="运行 python -m patchir 的解释器，默认当前解释器")
    p.add_argument("--levels", type=int, nargs="+", default=list(LEVELS),
                   choices=LEVELS, metavar="O",
                   help="评估哪些优化级别，默认 0 1 2 3；O3 文件始终用来筛选有效样本")
    p.add_argument("--jobs", type=int, default=4,
                   help="并行 PatchIR 子进程数量，默认 4")
    p.add_argument("--timeout", type=float, default=300,
                   help="每个样本/优化级别的超时秒数，默认 300")
    p.add_argument("--limit", type=int, default=0,
                   help="只运行前 N 个 O3 有效的样本，默认 0 表示全部")
    p.add_argument("--progress-every", type=int, default=100,
                   help="每完成 N 次任务打印一次进度，默认 100")
    p.add_argument("--print-first-failures", type=int, default=10,
                   help="启动阶段直接显示前 N 次失败原因，默认 10")
    p.add_argument("--temp-root", type=Path, default=None,
                   help="临时 diff 目录的父目录，默认系统临时目录；不能位于 samples 内")
    return p


def is_within(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def ir_pair(sample_dir: Path, opt: int) -> tuple[Path, Path]:
    return (
        sample_dir / f"before_clang_o{opt}.ll",
        sample_dir / f"after_clang_o{opt}.ll",
    )


def count_patchir_diff(diff_path: Path) -> tuple[int, int, str]:
    """Count actual +/- change records in unified OR headerless PatchIR diff.

    The PatchIR CLI may emit a valid +/- diff without the usual @@ -a,b +c,d @@
    hunk headers. It must not be marked as a failed generation for that alone.
    File headers (--- before, +++ after) are excluded from counts. If the
    output contains neither change records nor recognizable diff framing,
    fail rather than silently reporting zero changed lines.
    """
    text = diff_path.read_text(encoding="utf-8", errors="replace")
    # Some CLI implementations may colorize redirected output.
    ansi_escape = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
    lines = [ansi_escape.sub("", l) for l in text.splitlines()]
    if not any(line.strip() for line in lines):
        return 0, 0, "empty"

    hunk = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@")
    has_hunk = any(hunk.match(line) for line in lines)
    header_before = any(re.match(r"^---(?:\s|$)", l) for l in lines)
    header_after = any(re.match(r"^\+\+\+(?:\s|$)", l) for l in lines)
    has_diff_headers = header_before and header_after

    added = deleted = 0
    in_hunk = not has_hunk  # headerless mode counts + and - anywhere
    for line in lines:
        if hunk.match(line):
            in_hunk = True
            continue
        if line.startswith("diff --git "):
            in_hunk = False if has_hunk else True
            continue
        if not in_hunk:
            continue
        # Headers are NOT changed lines: --- before, +++ after.
        if re.match(r"^---(?:\s|$)", line) or re.match(r"^\+\+\+(?:\s|$)", line):
            continue
        if line.startswith("+"):
            added += 1
        elif line.startswith("-"):
            deleted += 1

    if added or deleted:
        return added, deleted, "unified" if has_hunk else "headerless"
    if has_hunk:
        return 0, 0, "unified_no_changes"
    if has_diff_headers:
        # A header-only diff is valid syntactically, but semantically suspect
        # when before/after input IR differ. The existing suspicious-zero CSV
        # handles that check.
        return 0, 0, "headers_only"

    # A nonempty artifact with no parseable changes or diff headers could
    # contain an error, summary JSON, or some unrelated output format.
    preview = " | ".join(line[:140] for line in lines[:6])
    raise ValueError(f"非空输出无 +/- 记录和合法 diff 文件头；前几行: {preview!r}")


def evaluate_one(
    sample: str,
    opt: int,
    before: Path,
    after: Path,
    scratch: Path,
    project_root: Path,
    python: str,
    timeout: float,
) -> dict[str, Any]:
    out = scratch / f"{sample}_o{opt}.diff"
    cmd = [python, "-m", "patchir", "function-diff", str(before), str(after), "-o", str(out)]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(project_root) + os.pathsep + env.get("PYTHONPATH", "")
    t0 = time.perf_counter()
    row: dict[str, Any] = {
        "sample": sample, "opt": f"O{opt}", "status": "failed",
        "added": "", "deleted": "", "changed_lines": "",
        "seconds": "", "input_ir_same": "", "diff_format": "", "error_type": "", "error": "",
    }
    try:
        result = subprocess.run(
            cmd, cwd=str(project_root), env=env, capture_output=True,
            text=True, errors="replace", timeout=timeout, check=False,
        )
        if result.returncode != 0:
            msg = (result.stderr or result.stdout or "子进程未输出错误信息").strip()
            row["error_type"] = "patchir_exit"
            raise RuntimeError(f"exit={result.returncode}: {msg[-2400:]}")
        if not out.is_file():
            row["error_type"] = "missing_diff"
            raise FileNotFoundError("PatchIR 返回成功但未创建 -o 指定的 diff 文件")
        try:
            added, deleted, diff_format = count_patchir_diff(out)
        except Exception:
            row["error_type"] = "diff_parse"
            raise
        row.update(status="ok", added=added, deleted=deleted,
                   changed_lines=added + deleted, diff_format=diff_format)
        if added == 0 and deleted == 0:
            # Helps spot suspicious zero-diff outputs; not a semantic oracle.
            row["input_ir_same"] = filecmp.cmp(before, after, shallow=False)
    except subprocess.TimeoutExpired:
        row.update(status="timeout", error_type="timeout", error=f"超过 {timeout:g} 秒")
    except Exception as exc:
        if not row["error_type"]:
            row["error_type"] = "other_exception"
        row.update(status="failed", error=f"{type(exc).__name__}: {exc}"[-2500:])
    finally:
        row["seconds"] = round(time.perf_counter() - t0, 3)
        try:
            out.unlink(missing_ok=True)
        except OSError:
            pass
    return row


def percentile(numbers: list[int], percent: float) -> float | None:
    if not numbers:
        return None
    arr = sorted(numbers)
    pos = (len(arr) - 1) * percent / 100
    left, right = math.floor(pos), math.ceil(pos)
    return round(arr[left] + (arr[right] - arr[left]) * (pos - left), 2)


def summary_for_rows(opt: int, rows: list[dict[str, Any]], eligible_count: int) -> dict[str, Any]:
    ok = [r for r in rows if r["status"] == "ok"]
    attempted = sum(r["status"] != "missing_pair" for r in rows)
    total = [int(r["changed_lines"]) for r in ok]
    added = [int(r["added"]) for r in ok]
    deleted = [int(r["deleted"]) for r in ok]
    zero = sum(v == 0 for v in total)
    suspicious_zero = sum(r["changed_lines"] == 0 and r["input_ir_same"] is False for r in ok)
    return {
        "opt": f"O{opt}",
        "eligible_samples": eligible_count,
        "available_pairs": attempted,
        "attempted": attempted,
        "success": len(ok),
        "failed": attempted - len(ok),
        "missing_pairs": len(rows) - attempted,
        "success_rate": round(len(ok) / attempted * 100, 2) if attempted else None,
        "added_sum": sum(added), "deleted_sum": sum(deleted),
        "changed_sum": sum(total),
        "added_mean": round(statistics.mean(added), 2) if added else None,
        "deleted_mean": round(statistics.mean(deleted), 2) if deleted else None,
        "changed_mean": round(statistics.mean(total), 2) if total else None,
        "changed_min": min(total) if total else None,
        "changed_p50": percentile(total, 50),
        "changed_p90": percentile(total, 90),
        "changed_p99": percentile(total, 99),
        "changed_max": max(total) if total else None,
        "zero_diff": zero,
        "zero_diff_rate": round(zero / len(ok) * 100, 2) if ok else None,
        "suspicious_zero": suspicious_zero,
    }


def get_git_revision(project_root: Path) -> dict[str, Any]:
    try:
        rev = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=project_root, text=True,
            capture_output=True, timeout=5, check=True,
        ).stdout.strip()
        changed = subprocess.run(
            ["git", "status", "--porcelain"], cwd=project_root, text=True,
            capture_output=True, timeout=10, check=True,
        ).stdout.strip()
        return {"commit": rev, "dirty_worktree": bool(changed)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty_worktree": None}


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def show_table(summaries: list[dict[str, Any]], title: str) -> None:
    print(f"\n{title}")
    print(f"{'Opt':<5} {'成功/尝试':>13} {'增行均值':>11} {'删行均值':>11} "
          f"{'总行均值':>11} {'P50':>9} {'P90':>9} {'P99':>9} {'零差异':>9}")
    print("-" * 95)
    for r in summaries:
        def fmt(v: Any) -> str:
            return "-" if v is None else str(v)
        print(f"{r['opt']:<5} {str(r['success']) + '/' + str(r['attempted']):>13} "
              f"{fmt(r['added_mean']):>11} {fmt(r['deleted_mean']):>11} "
              f"{fmt(r['changed_mean']):>11} {fmt(r['changed_p50']):>9} "
              f"{fmt(r['changed_p90']):>9} {fmt(r['changed_p99']):>9} "
              f"{str(r['zero_diff']):>9}")


def main() -> int:
    args = argument_parser().parse_args()
    args.samples_dir = args.samples_dir.expanduser().resolve()
    args.output_dir = args.output_dir.expanduser().resolve()
    args.project_root = args.project_root.expanduser().resolve()
    levels = sorted(set(args.levels))

    if not args.samples_dir.is_dir():
        raise SystemExit(f"samples 目录不存在: {args.samples_dir}")
    if not args.project_root.is_dir():
        raise SystemExit(f"PatchIR 项目目录不存在: {args.project_root}")
    if is_within(args.output_dir, args.samples_dir):
        raise SystemExit("--output-dir 不能位于 --samples-dir 内，以免污染原始样本")
    if args.jobs < 1 or args.timeout <= 0 or args.limit < 0 or args.progress_every < 1:
        raise SystemExit("--jobs >= 1、--timeout > 0、--limit >= 0、--progress-every >= 1")
    if args.temp_root is not None:
        args.temp_root = args.temp_root.expanduser().resolve()
        if not args.temp_root.is_dir():
            raise SystemExit(f"--temp-root 不存在: {args.temp_root}")
        if is_within(args.temp_root, args.samples_dir):
            raise SystemExit("--temp-root 不能位于 --samples-dir 内")

    sample_dirs = sorted((p for p in args.samples_dir.iterdir() if p.is_dir()),
                         key=lambda p: p.name)
    skipped = []
    valid_dirs = []
    for directory in sample_dirs:
        before3, after3 = ir_pair(directory, 3)
        if before3.is_file() and after3.is_file():
            valid_dirs.append(directory)
        else:
            missing = [p.name for p in (before3, after3) if not p.is_file()]
            skipped.append({"sample": directory.name, "reason": "missing_O3_pair",
                            "missing_files": ";".join(missing)})

    if args.limit:
        valid_dirs = valid_dirs[:args.limit]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    print(f"扫描样本文件夹: {len(sample_dirs)} | 缺少完整 O3、跳过: {len(skipped)} "
          f"| 本次评估: {len(valid_dirs)} | 优化级别: {', '.join('O' + str(x) for x in levels)}",
          flush=True)
    print(f"Diff 临时存放，任务完成后自动删除；统计文件: {args.output_dir}", flush=True)

    rows: list[dict[str, Any]] = []
    tasks = []
    for directory in valid_dirs:
        for opt in levels:
            before, after = ir_pair(directory, opt)
            if not before.is_file() or not after.is_file():
                missing = ", ".join(p.name for p in (before, after) if not p.is_file())
                rows.append({"sample": directory.name, "opt": f"O{opt}",
                             "status": "missing_pair", "added": "", "deleted": "",
                             "changed_lines": "", "seconds": "", "input_ir_same": "", "diff_format": "", "error_type": "missing_pair",
                             "error": f"缺少文件: {missing}"})
            else:
                tasks.append((directory.name, opt, before, after))

    started_at = datetime.now(timezone.utc).isoformat()
    completed = 0
    status_count: Counter[str] = Counter()
    error_types: Counter[str] = Counter()
    shown_failures = 0
    if args.print_first_failures < 0:
        raise SystemExit("--print-first-failures 必须 >= 0")
    # Limit in-flight subprocesses to avoid creating tens of thousands of futures.
    # Keep a streaming diagnostics file: even if interrupted, failure reasons
    # from finished tasks are preserved. Scratch diffs remain temporary.
    with (args.output_dir / "failures_live.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as live_f:
        live_writer = csv.DictWriter(live_f, fieldnames=DETAIL_FIELDS, extrasaction="ignore")
        live_writer.writeheader()
        live_f.flush()
        with tempfile.TemporaryDirectory(
            prefix="patchir-eval-", dir=str(args.temp_root) if args.temp_root else None
        ) as tmp:
            scratch = Path(tmp)
            task_iter = iter(tasks)
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                pending = {}

                def submit_next() -> bool:
                    try:
                        sample, opt, before, after = next(task_iter)
                    except StopIteration:
                        return False
                    fut = pool.submit(evaluate_one, sample, opt, before, after, scratch,
                                      args.project_root, args.python, args.timeout)
                    pending[fut] = (sample, opt)
                    return True

                for _ in range(min(len(tasks), args.jobs * 2)):
                    submit_next()
                while pending:
                    done, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for future in done:
                        sample, opt = pending.pop(future)
                        try:
                            row = future.result()
                        except Exception as exc:
                            row = {"sample": sample, "opt": f"O{opt}",
                                   "status": "failed", "added": "", "deleted": "",
                                   "changed_lines": "", "seconds": "", "input_ir_same": "",
                                   "diff_format": "", "error": f"线程异常: {type(exc).__name__}: {exc}"}
                        rows.append(row)
                        completed += 1
                        status_count[row["status"]] += 1
                        if row["status"] in ("failed", "timeout"):
                            typ = row.get("error_type") or "other_exception"
                            error_types[typ] += 1
                            live_writer.writerow(row)
                            live_f.flush()
                            if shown_failures < args.print_first_failures:
                                shown_failures += 1
                                msg = (row.get("error") or "").replace("\n", " | ")
                                print(f"  [失败案例 {shown_failures}] {sample} O{opt} "
                                      f"类型={typ}: {msg[-360:]}", flush=True)
                        if completed % args.progress_every == 0 or completed == len(tasks):
                            print(f"[{completed}/{len(tasks)}] "
                                  f"成功 {status_count['ok']} | 超时 {status_count['timeout']} "
                                  f"| 失败 {status_count['failed']} "
                                  f"| 失败原因 {dict(error_types)}", flush=True)
                        submit_next()

    order = {f"O{opt}": i for i, opt in enumerate(levels)}
    rows.sort(key=lambda r: (r["sample"], order[r["opt"]]))
    summaries = [summary_for_rows(opt, [r for r in rows if r["opt"] == f"O{opt}"],
                                  len(valid_dirs)) for opt in levels]

    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["sample"], {})[row["opt"]] = row
    paired = []
    for sample, sample_rows in sorted(grouped.items()):
        if all(sample_rows.get(f"O{x}", {}).get("status") == "ok" for x in levels):
            item: dict[str, Any] = {"sample": sample}
            for opt in levels:
                r = sample_rows[f"O{opt}"]
                item[f"o{opt}_added"] = r["added"]
                item[f"o{opt}_deleted"] = r["deleted"]
                item[f"o{opt}_changed"] = r["changed_lines"]
            paired.append(item)

    paired_sample_names = {item["sample"] for item in paired}
    paired_summaries = [
        summary_for_rows(opt,
                         [r for r in rows if r["sample"] in paired_sample_names
                          and r["opt"] == f"O{opt}"], len(paired))
        for opt in levels
    ]

    write_csv(args.output_dir / "details.csv", DETAIL_FIELDS, rows)
    write_csv(args.output_dir / "summary.csv", SUMMARY_FIELDS, summaries)
    write_csv(args.output_dir / "paired_summary.csv", SUMMARY_FIELDS, paired_summaries)
    write_csv(args.output_dir / "paired_cases.csv",
              ["sample"] + [f"o{x}_{field}" for x in levels
                            for field in ("added", "deleted", "changed")], paired)
    write_csv(args.output_dir / "skipped_samples.csv",
              ["sample", "reason", "missing_files"], skipped)
    failures = [r for r in rows if r["status"] in ("failed", "timeout")]
    write_csv(args.output_dir / "failures.csv", DETAIL_FIELDS, failures)
    suspicious = [r for r in rows if r["status"] == "ok"
                  and r["changed_lines"] == 0 and r["input_ir_same"] is False]
    write_csv(args.output_dir / "suspicious_zeros.csv", DETAIL_FIELDS, suspicious)

    report = {
        "started_utc": started_at, "finished_utc": datetime.now(timezone.utc).isoformat(),
        "samples_dir": str(args.samples_dir), "project_root": str(args.project_root),
        "scanned_sample_dirs": len(sample_dirs), "skipped_without_o3": len(skipped),
        "eligible_sample_dirs_evaluated": len(valid_dirs),
        "complete_successful_cases": len(paired), "levels": [f"O{x}" for x in levels],
        "jobs": args.jobs, "timeout_seconds": args.timeout,
        "patchir_git": get_git_revision(args.project_root),
        "suspicious_zero_count": len(suspicious),
        "status_counts": dict(Counter(r["status"] for r in rows)),
        "diff_format_counts": dict(Counter(r["diff_format"] for r in rows if r["status"] == "ok")),
        "error_type_counts": dict(error_types),
        "all_successful_per_level": summaries,
        "common_successful_cases_only": paired_summaries,
        "note": "changed_lines = added + deleted; P50/P90/P99 use linear-interpolated percentiles; "
                "diffs are temporary and are deleted; headerless +/- syntax is supported. "
                "Small diff is not proof of semantic correctness.",
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    show_table(summaries, "各优化级别：所有成功样本（每级别样本可能不同）")
    show_table(paired_summaries, f"相同样本横向比较（所有选定优化级别均成功，共 {len(paired)} 个样本）")
    print(f"\n详细结果: {args.output_dir / 'details.csv'}")
    print(f"聚合统计: {args.output_dir / 'summary.csv'}")
    print(f"同样本统计: {args.output_dir / 'paired_summary.csv'}")
    print(f"同样本明细: {args.output_dir / 'paired_cases.csv'}")
    print(f"失败明细: {args.output_dir / 'failures.csv'}")
    print(f"实时失败日志: {args.output_dir / 'failures_live.csv'}")
    print(f"失败原因分类: {dict(error_types)}")
    print(f"可疑零差异: {args.output_dir / 'suspicious_zeros.csv'}（{len(suspicious)} 条）")
    print(f"无效样本: {args.output_dir / 'skipped_samples.csv'}")
    print(f"JSON统计: {args.output_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

