#!/usr/bin/env python3
"""Compare matched Full/Lite datasets with an actual local tokenizer."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.lite_analysis import compare_profiles

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',required=True);p.add_argument('--lite',required=True)
    p.add_argument('--tokenizer',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();r=compare_profiles(a.full,a.lite,a.tokenizer,a.output)
    print(json.dumps({'counts':r['counts'],'overall':r['overall']},indent=2))
if __name__=='__main__':main()
