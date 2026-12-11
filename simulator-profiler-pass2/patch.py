"""Expose the existing per-addon frame threshold counters, not a rescaled estimate."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/c_api/c_addon_profiler.rs"
s=p.read_text()
old="        4 => addon.runtime.peak_ms,\n"
new=old+"""        5 => f64::from(addon.runtime.count_over_1ms),
        6 => f64::from(addon.runtime.count_over_5ms),
        8 => f64::from(addon.runtime.count_over_50ms),
"""
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
