"""Repair only the documented Retail deadly-debuff numeric selector.
Retain existing public validation, non-Retail behavior and all other API gates.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/c_api/c_spell_deadly_debuff.rs"
s=p.read_text()
old="""    let id =
        super::c_spell::read_public_spell_identifier_at(state, 1, "C_Spell.GetDeadlyDebuffInfo")?;"""
new="""    let id = read_deadly_debuff_identifier(state)?;"""
assert s.count(old)==1
s=s.replace(old,new,1)
anchor="fn find_warning(state: &LuaState, id: Option<u32>) -> LuaResult<Option<DeadlyDebuffInfo>> {"
helper="""// Retail 12.1.5.70783 SpellDocumentation.lua:82 permits SecretArguments
// AllowedWhenTainted. The existing host-only numeric-selector bridge avoids
// declassification, retains taint/revocation, and leaves secret strings outside
// this bounded candidate. No raw identifier is published by this endpoint.
fn read_deadly_debuff_identifier(state: &LuaState) -> LuaResult<Option<u32>> {
    let value = crate::lua_bridge::stack_val(state, 1);
    if cfg!(all(feature = "retail-12-0-5", any(feature = "profile-retail", feature = "client-ptr")))
        && rilua::table_security::secret_payload_kind(state, value)
            == Some(rilua::table_security::SecretPayloadKind::Number)
    {
        return rilua::table_security::inspect_host_secret_number(state, value, |number| {
            let id = number as u32;
            if number.is_finite() && f64::from(id) == number {
                super::c_spell::read_spell_identifier_value(state, Val::Num(number))
            } else {
                Err(rilua::runtime_error(
                    "C_Spell.GetDeadlyDebuffInfo: expected finite integral u32 secret selector",
                ))
            }
        });
    }
    super::c_spell::read_public_spell_identifier_at(state, 1, "C_Spell.GetDeadlyDebuffInfo")
}

"""
assert s.count(anchor)==1
p.write_text(s.replace(anchor,helper+anchor,1))
