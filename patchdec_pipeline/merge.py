"""Re-index all batches globally and reuse verified per-batch augmentation results."""
import json
from pathlib import Path
from .store import connect, create, discard_empty_index
from .progress import emit


def merge_caches(path, inputs, caches, resume=False):
    if not caches:
        raise ValueError('no batch caches')
    specs=[]
    for cache in caches:
        source=connect(cache)
        try:
            if source.execute("SELECT COUNT(*) FROM rows WHERE selected=1 AND status='pending'").fetchone()[0]:
                raise ValueError('incomplete batch cache: '+str(cache))
            specs.append(json.loads(source.execute("SELECT value FROM meta WHERE key='spec'").fetchone()[0]))
        finally:
            source.close()
    cfg=specs[0]['config']
    if any(s['config']!=cfg or s['limit_per_project_opt'] for s in specs):
        raise ValueError('batch configurations differ or pilot cache supplied')
    # create() applies all global blocks before any per-batch results are copied.
    if resume and discard_empty_index(path):resume=False
    db=create(path, inputs, cfg, resume=resume)
    try:
        total=db.execute("SELECT COUNT(*) FROM rows WHERE status='pending'").fetchone()[0]
        completed=0
        emit('global-merge',completed,total)
        for cache in caches:
            source=connect(cache)
            try:
                with db:
                    for sid,payload,status,result,error in source.execute('SELECT sid,payload,status,result,error FROM rows'):
                        row=db.execute('SELECT payload,status FROM rows WHERE sid=?',(sid,)).fetchone()
                        if row is None or row[0]!=payload:
                            raise ValueError('batch row not identical to global input: '+sid)
                        if row[1]!='pending':
                            continue
                        if status not in ('ok','failed'):
                            raise ValueError('unexpected local status for globally eligible row: '+sid)
                        if status=='ok' and not result:
                            raise ValueError('missing batch result: '+sid)
                        db.execute('UPDATE rows SET status=?,result=?,error=? WHERE sid=?',(status,result,error,sid))
                        completed+=1
                        emit('global-merge',completed,total)
            finally:
                source.close()
        if db.execute("SELECT COUNT(*) FROM rows WHERE status='pending'").fetchone()[0]:
            raise ValueError('global inputs lack batch results')
        return db
    except BaseException:
        db.close()
        raise
