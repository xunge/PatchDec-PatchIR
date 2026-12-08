#!/usr/bin/env python3
"""Generate a compact Clang 18 dataset from batches of local Git histories."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.generation import main

if __name__=='__main__':
    raise SystemExit(main())
