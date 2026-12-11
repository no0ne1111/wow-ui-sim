"""CPU pass 1: publish LastTime and time the direct native event dispatch path.
Preserve existing span de-duplication, watchdog, aura and memory behavior.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(path, old, new):
    p=root/path
    s=p.read_text()
    if s.count(old)!=1:
        raise RuntimeError(f"{path}: expected one anchor: {old[:90]}")
    p.write_text(s.replace(old,new,1))

replace("src/c_api/c_addon_profiler.rs",
'''        4 => addon.runtime.peak_ms,''',
'''        3 => addon.runtime.recent_frames.back().copied().unwrap_or(0.0),
        4 => addon.runtime.peak_ms,''')
replace("src/c_api/c_addon_profiler.rs",
'''        4 => state.app_frame_metrics.peak_ms,''',
'''        3 => state.app_frame_metrics.recent_frame_ms.back().copied().unwrap_or(0.0),
        4 => state.app_frame_metrics.peak_ms,''')
# Direct native events use a different handler path from the instrumented
# high-level dispatcher. Attribute completed spans with the same Retail
# overlap subtraction used by timers and normal frame dispatch.
replace("src/lua_api/script_helpers/event_dispatch.rs",
'''        if let Err(error) =
            super::call_frame_handler_state(state, widget_id, handler, &call_args, Some(event_name))
        {
            call_error_handler_state(state, &error);
        }''',
'''        let owner = handler_owner_addon(state, widget_id);
        let started = Instant::now();
        let result =
            super::call_frame_handler_state(state, widget_id, handler, &call_args, Some(event_name));
        record_frame_timing(state, owner, &started);
        if let Err(error) = result {
            call_error_handler_state(state, &error);
        }''')
