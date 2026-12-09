#!/usr/bin/env python3
"""Convert immutable minimal training splits to independently gated task SFT."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.task_data import convert, TASKS

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--deduplicate',action='store_true',help='Collapse exact task input+label pairs; preserve members in sidecars')
    parser.add_argument('--tasks',nargs='+',choices=list(TASKS)+['all'],help='Defaults to historical three tasks; all selects all five')
    parser.add_argument('--llvm-cache',type=Path,help='Explicit upstream LLVM18 cache with original quality proof')
    args=parser.parse_args()
    print(json.dumps(convert(args.input,args.output,args.deduplicate,tasks='all' if args.tasks==['all'] else args.tasks,llvm_cache=args.llvm_cache),indent=2))
