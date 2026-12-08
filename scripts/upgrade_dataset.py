#!/usr/bin/env python3
"""Standalone captured-workspace migration, merge, statistics and audit CLI."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.upgrade import cli
if __name__=='__main__':raise SystemExit(cli())
