"""Recompute source diffs and PatchIR from verified immutable Clang18 captures."""
from . import common

ASSEMBLY_FIELDS=('assembly_raw_before','assembly_raw_after',
                 'assembly_normalized_before','assembly_normalized_after')
FROZEN_FIELDS=('source_before','source_after','source_canonical_before','source_canonical_after',*ASSEMBLY_FIELDS)
REFRESH_PROTOCOL='cached-context-refresh-v1'



def source_diff_identity():
    """Freeze both the diff protocol and optional parser installation in journals."""
    import importlib.metadata
    from .source_diff import SOURCE_DIFF_VERSION
    versions={}
    for name in ('tree-sitter','tree-sitter-c'):
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]='unavailable'
    return {'source_diff_version':SOURCE_DIFF_VERSION,'source_diff_parser_versions':versions}

def prepare_row(row,source_diff_mode='ast',**verification):
    """Verify original complete artifacts before accepting any cached model text."""
    from .assembly_upgrade import reextract_row
    from .source_diff import source_diff_details
    checked=reextract_row(row,**verification)
    if row.get('assembly_protocol')!='elf-intel-v1.1' or checked.get('assembly_protocol')!=row.get('assembly_protocol'):
        raise ValueError('refresh requires unchanged current assembly protocol')
    for key in FROZEN_FIELDS:
        if checked[key]!=row[key]:raise ValueError('refresh would change frozen source/assembly field: '+key)
    patch,quality=source_diff_details(row['source_canonical_before'],row['source_canonical_after'],mode=source_diff_mode)
    common.roundtrip(patch,row['source_canonical_before'],row['source_canonical_after'])
    checked['source_canonical_diff']=patch
    checked['source_diff_quality']={'requested_mode':source_diff_mode,**quality}
    return checked


def compute_patchir(row,config):
    """Always rerun opt on saved complete IR; prior PatchIR is never consulted."""
    from .upgrade import augment
    return augment(row,config)


def regression(row,refreshed,result,prior_result=None):
    prior_result=prior_result or {}
    return {'sample_id':row['sample_id'],'function_name':row['function_name'],'optimization':row.get('optimization'),
            'source_changed_lines_before':common.changed(row['source_canonical_diff']),
            'source_changed_lines_after':common.changed(refreshed['source_canonical_diff']),
            'patchir_changed_lines_before':common.changed(prior_result['patchir_diff']) if prior_result.get('patchir_diff') else None,
            'patchir_changed_lines_after':common.changed(result['patchir_diff']),
            'prior_alignment_quality':prior_result.get('patchir_quality',{}),
            'alignment_quality':result.get('patchir_quality',{}),
            'source_diff_quality':refreshed['source_diff_quality'],
            'assembly_unchanged':all(row[k]==refreshed[k] for k in ASSEMBLY_FIELDS)}


def refresh(args):
    from .upgrade import upgrade
    args.command='refresh'
    return upgrade(args)
