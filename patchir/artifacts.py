"""Staged artifact publication with preflight and rollback."""
import json
import shutil
import tempfile
from pathlib import Path
from .errors import PatchIRError


def write_json(path, value):
    path = Path(path)
    with tempfile.TemporaryDirectory(prefix='.json-', dir=path.parent) as td:
        staged = Path(td)/'value.json'
        staged.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
        staged.replace(path)



def publish(files):
    """Preflight all destinations; rollback replaced files on publication errors.

    This is not a concurrent-reader transaction or crash-durable directory swap.
    """
    files = list(files)
    for _, dest in files:
        if dest.exists() and not dest.is_file():
            raise PatchIRError(f'output destination is not a file: {dest}')
    with tempfile.TemporaryDirectory(prefix='.rollback-', dir=files[0][1].parent) as td:
        backups = {}
        for index, (_, dest) in enumerate(files):
            if dest.exists():
                backup=Path(td)/str(index); shutil.copy2(dest,backup); backups[dest]=backup
        replaced=[]
        try:
            for source,dest in files:
                source.replace(dest); replaced.append(dest)
        except BaseException:
            for dest in reversed(replaced):
                if dest in backups: shutil.copy2(backups[dest],dest)
                else: dest.unlink()
            raise

