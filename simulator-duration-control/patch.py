"""Bounded candidate: add only observed native duration arithmetic operations.
Requires the verified subtraction-only patch first. No API security gate changes.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, old, new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1, (path, old[:100], s.count(old))
    p.write_text(s.replace(old,new,1))
p=root/"src/vm/execute.rs"
s=p.read_text()
start=s.index("                    } else if is_secret_value(state, b_val) || is_secret_value(state, c_val) {",s.index("OpCode::Sub =>"))
end=s.index("                    } else {\n                        state.call_stack[state.ci].saved_pc = pc;",start)
branch=s[start:end]
assert "wrap_host_secret_number(state, nb - nc)" in branch
div=branch.replace("wrap_host_secret_number(state, nb - nc)","wrap_host_secret_number(state, nb / nc)").replace("native\n                        // cooldown setter","native\n                        // duration consumer")
edit("src/vm/execute.rs",
     "                        state.stack_set(ra, Val::Num(nb / nc));\n                    } else {\n                        state.call_stack[state.ci].saved_pc = pc;",
     "                        state.stack_set(ra, Val::Num(nb / nc));\n"+div+"                    } else {\n                        state.call_stack[state.ci].saved_pc = pc;")
edit("src/stdlib/math.rs","use crate::error::{LuaError, LuaResult, RuntimeError};","use crate::error::{LuaError, LuaResult, RuntimeError};\nuse crate::table_security::{checked_subtraction_operand, is_secret_value, wrap_host_secret_number};")
edit("src/stdlib/math.rs","/// Extracts an integer argument (truncates float), matching `luaL_checkint`.","""/// Duration-only arithmetic path; do not broaden check_number for other APIs.
/// Guard every wrapped numeric argument and keep secret provenance on results.
fn check_duration_number(state: &LuaState, name: &str, n: usize) -> LuaResult<(f64, bool)> {
    let value = arg(state, n);
    if !is_secret_value(state, value) {
        return Ok((check_number(state, name, n)?, false));
    }
    let Val::Num(number) = checked_subtraction_operand(state, value, None)? else {
        return Err(bad_argument(name, n + 1, "number expected"));
    };
    Ok((number, true))
}
fn push_duration_num(state: &mut LuaState, n: f64, secret: bool) -> LuaResult<u32> {
    if !secret {
        return push_num(state, n);
    }
    let result = wrap_host_secret_number(state, n);
    state.stack_set(state.base, result);
    state.top = state.base + 1;
    Ok(1)
}

/// Extracts an integer argument (truncates float), matching `luaL_checkint`.""")
edit("src/stdlib/math.rs", """pub fn math_ceil(state: &mut LuaState) -> LuaResult<u32> {
    let x = check_number(state, "ceil", 0)?;
    push_num(state, x.ceil())
}""","""pub fn math_ceil(state: &mut LuaState) -> LuaResult<u32> {
    let (x, secret) = check_duration_number(state, "ceil", 0)?;
    push_duration_num(state, x.ceil(), secret)
}""")
edit("src/stdlib/math.rs", """    let mut dmax = check_number(state, "max", 0)?;
    for i in 1..n {
        let d = check_number(state, "max", i)?;
        if d > dmax {
            dmax = d;
        }
    }
    push_num(state, dmax)""","""    let (mut dmax, mut secret) = check_duration_number(state, "max", 0)?;
    for i in 1..n {
        let (d, arg_secret) = check_duration_number(state, "max", i)?;
        secret |= arg_secret;
        if d > dmax {
            dmax = d;
        }
    }
    push_duration_num(state, dmax, secret)""")
# Update the original narrow helper name and documentation to match its new consumers.
for f in ("src/table_security.rs","src/vm/execute.rs","src/stdlib/math.rs"):
    p=root/f
    p.write_text(p.read_text().replace("checked_subtraction_operand","checked_duration_operand"))
p=root/"src/table_security.rs"
s=p.read_text()
s=s.replace("//! subtraction and ordering; subtraction retains secret result provenance.","//! subtraction, division, guarded duration math, and ordering; arithmetic retains secret result provenance.")
s=s.replace("Inspect only authentic wrapped numbers for native cooldown subtraction.","Inspect only authentic wrapped numbers for guarded native duration arithmetic.")
p.write_text(s)
