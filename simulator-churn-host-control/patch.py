from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/lua_api/globals/real/performance_metrics.rs"
s=p.read_text()
old="    for n in [row.live_bytes, row.new_bytes, row.live_objects, row.new_objects] {\n        state.push(Val::Num(n as f64));\n    }\n    Ok(4)"
new="    for n in [row.live_bytes, row.new_bytes, row.live_objects, row.new_objects, row.table_storage_bytes] {\n        state.push(Val::Num(n as f64));\n    }\n    Ok(5)"
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
