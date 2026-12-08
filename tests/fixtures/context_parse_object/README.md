# Real Clang18 parse_object O1 analysis

Frozen before / unaligned-after LLVM analysis from the complete historical
modules captured in `/home/jiang/projects/patchdec/runs/cjson_v11_preview`.
Only the target function and module analysis header are retained; large origin
tracking for unrelated functions is omitted. These JSON files are matching
fixtures, not standalone executable modules.

sample_id: 356a9a7cf16d46c3beeb8f1b3bf6141a504ed1d121c9ecfe1227d4a57906379a
before original module SHA256: 6ca618cc16d9cb4e5a5cd41e141201eac7961c311e7e2d4e2f63118ee3913f3d
after original module SHA256: 1fff808bcbda4df5e7b44ed8681434575ba0e08b10f6e7a56df04e211b0d0815

Native regression uses those complete original modules, not reconstructed IR
from these fixtures. Unit assertions locate roles by PHI types and actual call
sites rather than hardcoding sample block numbers in the production algorithm.
