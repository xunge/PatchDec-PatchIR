"""Optional JSONL progress events; only coordinators emit, one renderer reads."""
import json
import os
import time
from pathlib import Path


def emit(stage, completed, total, **details):
    path = os.environ.get('PATCHDEC_PROGRESS_FILE')
    if not path:
        return
    record = dict(stage=stage, completed=completed, total=total, time=time.time(), **details)
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + '\n')


class ProgressReader:
    def __init__(self):
        self.offsets = {}
        self.states = {}

    def read(self, path):
        path = Path(path)
        if not path.exists():
            return self.states.get(path, {})
        with path.open(encoding='utf-8') as stream:
            stream.seek(self.offsets.get(path, 0))
            while True:
                start = stream.tell()
                line = stream.readline()
                if not line or not line.endswith('\n'):
                    stream.seek(start)
                    break
                self.states[path] = json.loads(line)
            self.offsets[path] = stream.tell()
        return self.states.get(path, {})


def progress_table(reader, paths, finished, total):
    """Render the latest measured stage counters, preserving unknown totals."""
    from rich.table import Table
    from rich.progress_bar import ProgressBar
    table = Table(title=f'Batches {finished}/{total} finished', expand=True)
    for name in ('Batch', 'Stage', 'Progress', 'Completed', 'Project'):
        table.add_column(name)
    for path in paths:
        state = reader.read(path)
        done, count = state.get('completed', 0), state.get('total', 0)
        table.add_row(path.parent.name, str(state.get('stage', 'waiting')),
                      ProgressBar(total=count or None, completed=done),
                      f'{done}/{count or "?"}', str(state.get('project', '')))
    return table
