"""Compatibility imports for the public workflow API.

Implementations live in focused modules; scripts can keep importing this facade.
"""
from .errors import PatchIRError
from .artifacts import write_json, publish
from .toolchain import Toolchain, run, normalize
from .comparison import compare, diff
from .function_diff import function_diff
from .batch import batch

__all__ = ["PatchIRError", "Toolchain", "run", "normalize", "compare", "diff",
           "function_diff", "batch", "write_json", "publish"]
