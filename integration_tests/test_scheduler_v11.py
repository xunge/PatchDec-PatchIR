import multiprocessing as mp
import os
import time
from pathlib import Path

from patchdec_pipeline.generation import parser


def _slot_worker(root, queue):
    from patchdec_pipeline.resources import resource_slot
    os.environ['PATCHDEC_RESOURCE_ROOT'] = root
    os.environ['PATCHDEC_LIMIT_COMPILE'] = '1'
    with resource_slot('compile'):
        queue.put(('enter', time.monotonic()))
        time.sleep(.12)
        queue.put(('exit', time.monotonic()))


def test_global_slots_bound_processes_and_release(tmp_path):
    ctx = mp.get_context('spawn'); queue = ctx.Queue()
    workers = [ctx.Process(target=_slot_worker, args=(str(tmp_path), queue)) for _ in range(3)]
    for worker in workers: worker.start()
    events = [queue.get(timeout=10) for _ in range(6)]
    for worker in workers:
        worker.join(10)
        assert worker.exitcode == 0
    assert [kind for kind, _ in sorted(events, key=lambda e:e[1])] == ['enter', 'exit'] * 3


def test_scheduler_options():
    a = parser().parse_args(sum(([f'--{k}', '/tmp/x'] for k in ('patchdec-root','git-root','base-config','work-root','out')), []))
    assert (a.batch_size, a.batch_processes) == (5, 9)
    assert (a.global_build_jobs, a.global_normalize_jobs, a.global_patchir_jobs) == (9,9,9)
    assert (a.limit_commits, a.limit_pairs) == (0,0)
    assert (a.assembly_format,a.assembly_data_mode) == ('compact','referenced-constants')


def test_rich_progress_table_tracks_real_counts(tmp_path):
    from patchdec_pipeline.progress import progress_table, ProgressReader
    from rich.console import Console
    import io, json
    path=tmp_path/'batch-01'/'events.jsonl';path.parent.mkdir()
    path.write_text(json.dumps(dict(stage='normalize',completed=3,total=8))+'\n')
    output=io.StringIO()
    Console(file=output,width=100).print(progress_table(ProgressReader(),[path],0,1))
    assert 'normalize' in output.getvalue() and '3/8' in output.getvalue()


def test_slot_released_when_worker_is_terminated(tmp_path):
    ctx=mp.get_context('spawn');queue=ctx.Queue()
    first=ctx.Process(target=_slot_worker,args=(str(tmp_path),queue));first.start()
    assert queue.get(timeout=10)[0]=='enter'
    first.terminate();first.join(10)
    second=ctx.Process(target=_slot_worker,args=(str(tmp_path),queue));second.start()
    assert queue.get(timeout=10)[0]=='enter'
    second.join(10)
    assert second.exitcode==0
