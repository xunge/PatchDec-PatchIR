"""Measured stage counts, kept in work reports rather than training fields."""
from collections import Counter
import json
from pathlib import Path
import sqlite3
from .common import write_json


def workflow_report(work, batches, db, manifest):
    work=Path(work);counts=Counter();detail=[]
    for batch in batches:
        directory=work/f'batch-{batch["index"]:02d}'
        state=directory/'workspace/state.db'
        measured=Counter()
        with sqlite3.connect(state.resolve().as_uri()+'?mode=ro',uri=True) as source:
            measured['raw_patches']=source.execute('SELECT COUNT(*) FROM pairs').fetchone()[0]
            measured['compilation_success_variants']=source.execute("SELECT COUNT(*) FROM variants WHERE state='ok'").fetchone()[0]
            measured['compilation_failed_variants']=source.execute("SELECT COUNT(*) FROM variants WHERE state!='ok'").fetchone()[0]
        report=Path(batch['cache']).parent/'normalization.sqlite.report.json'
        if report.is_file():
            r=json.loads(report.read_text());stages=r.get('pipeline_stages',{})
            measured['source_normalization_success_variants']=stages.get('source_normalization_success',r['total']['retained_variants'])
            measured['assembly_processing_success_variants']=stages.get('assembly_processing_success',r['total']['retained_variants'])
            measured['data_references_resolved']=stages.get('data_references_resolved',0)
        with sqlite3.connect(Path(batch['cache']).resolve().as_uri()+'?mode=ro',uri=True) as cache:
            measured['patchir_success_variants']=cache.execute("SELECT COUNT(*) FROM rows WHERE status='ok'").fetchone()[0]
        counts.update(measured);detail.append({'batch':batch['index'],**dict(measured)})
    conflicts={row[0] for row in db.execute("SELECT sid FROM blocks WHERE reason LIKE '%conflict%'")}
    conflicts.update(row[0] for row in db.execute("SELECT sid FROM ir_blocks WHERE reason LIKE '%conflict%'") )
    counts['label_conflict_variants']=len(conflicts)
    counts['final_training_variants']=sum(manifest['variants'].values())
    report={'counts':dict(counts),'batches':detail,'units':'raw_patches=unique mined function pairs; variants=optimization variants; data_references=per-instruction references across both sides'}
    write_json(work/'workflow-report.json',report)
    return report
