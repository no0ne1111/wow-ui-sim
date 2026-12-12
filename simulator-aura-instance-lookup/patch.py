from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/lua_api/globals/auras.rs"
s=p.read_text()
old='''fn get_aura_data_by_aura_instance_id(state: &mut LuaState) -> LuaResult<u32> {
    require_unit_aura_access(state, "C_UnitAuras.GetAuraDataByAuraInstanceID")?;
    let unit: String = Option::<String>::from_stack(state, 1)?.unwrap_or_default();
    let aura_id = Option::<f64>::from_stack(state, 2)?.unwrap_or_default() as i32;
    push_aura_by_instance_id(state, &unit, aura_id)?;
    Ok(1)
}'''
new='''fn get_aura_data_by_aura_instance_id(state: &mut LuaState) -> LuaResult<u32> {
    require_unit_aura_access(state, "C_UnitAuras.GetAuraDataByAuraInstanceID")?;
    let unit: String = Option::<String>::from_stack(state, 1)?.unwrap_or_default();
    // Generated API contract: SecretArguments = AllowedWhenUntainted.
    // Use the VM's checked decoder for this one argument only; keep the
    // existing UnitAuraAccess gate and protected output publication.
    let input = stack_val(state, 2);
    let aura_id = if cfg!(feature = "unit-aura-queries")
        && rilua::table_security::is_secret_value(state, input)
    {
        match rilua::table_security::unwrap_secret(state, input)? {
            Val::Num(n) if n.is_finite() && n.fract() == 0.0
                && n >= i32::MIN as f64 && n <= i32::MAX as f64 => n as i32,
            _ => return Err(rilua::runtime_error(
                "C_UnitAuras.GetAuraDataByAuraInstanceID: expected finite integral aura instance ID",
            )),
        }
    } else {
        Option::<f64>::from_stack(state, 2)?.unwrap_or_default() as i32
    };
    push_aura_by_instance_id(state, &unit, aura_id)?;
    Ok(1)
}'''
assert s.count(old)==1,"upstream lookup differs; stop instead of guessing"
p.write_text(s.replace(old,new))
