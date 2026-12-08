"""Cross-process Linux worker slots, automatically released on interruption.

All cooperating batches must share PATCHDEC_RESOURCE_ROOT. Capacities are read
from PATCHDEC_LIMIT_COMPILE, PATCHDEC_LIMIT_NORMALIZE and PATCHDEC_LIMIT_PATCHIR.
An unset root leaves standalone tools unconstrained. Never nest the same stage.
"""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import time


@contextmanager
def resource_slot(stage):
    if stage not in ('compile', 'normalize', 'patchir'):
        raise ValueError('unknown resource stage: '+stage)
    root = os.environ.get('PATCHDEC_RESOURCE_ROOT')
    if not root:
        yield
        return
    capacity = int(os.environ.get('PATCHDEC_LIMIT_'+stage.upper(), '9'))
    if capacity < 1:
        raise ValueError('resource capacity must be positive')
    directory = Path(root) / stage
    directory.mkdir(parents=True, exist_ok=True)
    held = None
    try:
        while held is None:
            for index in range(capacity):
                stream = (directory / f'{index:04d}.lock').open('a')
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    stream.close()
                else:
                    held = stream
                    break
            if held is None:
                time.sleep(.05)
        yield
    finally:
        if held is not None:
            fcntl.flock(held, fcntl.LOCK_UN)
            held.close()
