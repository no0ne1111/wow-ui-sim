#!/usr/bin/env python3
"""Candidate fix for pinned rilua's native nameplate aura cooldown subtraction.

This changes only trusted numeric subtraction and preserves secret results.
It uses the existing access/revocation guard. It does not change addon source,
Blizzard Lua, aura classification, publication, event taint, or other operators.
Native equivalence remains unverified until the original UI gate passes.
"""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == "dfb33a0df6e0e3d085c461e1506bec27ac0f642e"

def edit(path, old, new):
    file = root / path
    source = file.read_text()
    assert source.count(old) == 1, (path, old[:100], source.count(old))
    file.write_text(source.replace(old, new, 1))

edit("src/table_security.rs", "//! This is not a general secret-value VM: wrappers cannot participate in Lua\n//! arithmetic. Secret booleans support guarded control-flow and comparisons;\n//! secret numbers support guarded ordering. Other wrapped payloads remain opaque.", "//! This is not a general secret-value VM: secret numbers support guarded\n//! subtraction and ordering; subtraction retains secret result provenance.\n//! Secret booleans support guarded control-flow and comparisons. Other wrapped\n//! payloads and arithmetic operations remain opaque.")
edit("src/table_security.rs", "/// Unwrap to the original value for trusted host APIs, preserving table and\n", "/// Inspect only authentic wrapped numbers for native cooldown subtraction.\n/// Reuse the stack-wide access/revocation guard. Other secret payloads fail\n/// before reaching any Lua arithmetic metamethod.\npub(crate) fn checked_subtraction_operand(\n    state: &LuaState,\n    value: Val,\n    site: Option<OperandSite<'_>>,\n) -> LuaResult<Val> {\n    match secret_payload(state, value) {\n        Some(Val::Num(_)) => unwrap_secret_operand(state, value, \"perform arithmetic on\", site),\n        Some(_) => Err(secret_violation(state, \"perform arithmetic on\", value, site)),\n        None => Ok(value),\n    }\n}\n\n/// Unwrap to the original value for trusted host APIs, preserving table and\n")
edit("src/vm/execute.rs", "    is_secret_value, secret_violation,\n};", "    checked_subtraction_operand, is_secret_value, secret_violation, wrap_host_secret_number,\n};")
edit("src/vm/execute.rs", "                        state.stack_set(ra, Val::Num(nb - nc));\n                    } else {\n                        state.call_stack[state.ci].saved_pc = pc;\n                        call_bin_tm(\n                            state,\n                            b_val,\n                            c_val,\n                            ra,\n                            TMS::Sub,", "                        state.stack_set(ra, Val::Num(nb - nc));\n                    } else if is_secret_value(state, b_val) || is_secret_value(state, c_val) {\n                        let left_site = OperandSite {\n                            proto: &proto,\n                            pc,\n                            reg: (!is_k(instr.b())).then_some(instr.b() as usize),\n                        };\n                        let right_site = OperandSite {\n                            proto: &proto,\n                            pc,\n                            reg: (!is_k(instr.c())).then_some(instr.c() as usize),\n                        };\n                        let left = checked_subtraction_operand(state, b_val, Some(left_site))?;\n                        let right = checked_subtraction_operand(state, c_val, Some(right_site))?;\n                        let (Val::Num(nb), Val::Num(nc)) = (left, right) else {\n                            let (value, site) = if is_secret_value(state, b_val) {\n                                (b_val, left_site)\n                            } else {\n                                (c_val, right_site)\n                            };\n                            return Err(secret_violation(\n                                state, \"perform arithmetic on\", value, Some(site),\n                            ));\n                        };\n                        // Keep the result secret when passing it to the native\n                        // cooldown setter; never hand plaintext to a Lua callback.\n                        let result = wrap_host_secret_number(state, nb - nc);\n                        state.stack_set(ra, result);\n                    } else {\n                        state.call_stack[state.ci].saved_pc = pc;\n                        call_bin_tm(\n                            state,\n                            b_val,\n                            c_val,\n                            ra,\n                            TMS::Sub,")
