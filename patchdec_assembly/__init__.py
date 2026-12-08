"""Validated x86-64 ELF assembly projection, protocol 1.1.

Only binary evidence supplies instruction, symbol and constant contents.
"""
from pathlib import Path
import sys
_VENDOR=Path(__file__).resolve().parents[1]/'scripts'/'patchdec_v323'
if str(_VENDOR) not in sys.path:sys.path.insert(0,str(_VENDOR))
import binary32
from .core import render_pair, render, validate_pair, serialize_side
ASSEMBLY_PROTOCOL=PROTOCOL_VERSION='elf-intel-v1.1'

def extract_function(path,target,objdump='llvm-objdump-18',timeout=120,max_bytes=268435456,assembly_format='compact',assembly_data_mode='referenced-constants'):
    if assembly_format not in ('compact','addressed'):raise ValueError('invalid assembly format')
    if assembly_data_mode not in ('none','referenced-constants'):raise ValueError('invalid assembly data mode')
    cfg=dict(objdump=objdump,timeout=timeout,max_bytes=max_bytes,assembly_format=assembly_format,assembly_data_mode=assembly_data_mode)
    return binary32.Binary({'function_name':target,'metadata':{'object_before':str(path)}},'before',cfg)
