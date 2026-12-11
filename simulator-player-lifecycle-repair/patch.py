"""Bounded player lifecycle repair for the pinned Retail simulator.

Reuse the existing Forever expiry producer and UNIT_AURA secrecy policy.
RefreshPlayerAura is an A_Admin scenario input, not a game/addon API.
AddBuff/AddDebuff append semantics remain unchanged.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path, old, new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old[:120],s.count(old))
    p.write_text(s.replace(old,new,1))

for fn in ("pub(crate) fn expire_player_auras", "fn publish_aura_expiry"):
    edit("src/lua_api/globals/auras.rs",
         '#[cfg(feature = "client-wowforever")]\n'+fn,
         '#[cfg(any(feature = "client-retail", feature = "client-wowforever"))]\n'+fn)
edit("src/lua_api/on_update.rs",
     '    #[cfg(feature = "client-wowforever")]\n    super::globals::auras::expire_player_auras(state)?;',
     '    #[cfg(any(feature = "client-retail", feature = "client-wowforever"))]\n    super::globals::auras::expire_player_auras(state)?;')
edit("src/lua_api/globals/admin.rs",
     '    let b = b\n        .set_function("SetSpec", set_spec)?',
     '    #[cfg(feature = "client-retail")]\n    let b = b.set_function("RefreshPlayerAura", super::admin_buffs::refresh_player_aura)?;\n    let b = b\n        .set_function("SetSpec", set_spec)?')
anchor="pub(super) fn remove_buff(state: &mut LuaState) -> LuaResult<u32> {"
refresh="""/// Explicit scenario input: preserve aura identity, spell, caster, icon and
/// classification. Update duration and stacks only, then publish an ordinary
/// native incremental UNIT_AURA using the existing secret-context gate.
#[cfg(feature = "client-retail")]
pub(super) fn refresh_player_aura(state: &mut LuaState) -> LuaResult<u32> {
    use crate::lua_api::methods::{create_table, table_set, table_set_num};
    use rilua::{Val, runtime_error};

    let instance = f64::from_stack(state, 1)?;
    let duration = f64::from_stack(state, 2)?;
    let stacks = f64::from_stack(state, 3)?;
    if !instance.is_finite() || instance.fract() != 0.0
        || instance <= 0.0 || instance > f64::from(i32::MAX)
        || !duration.is_finite() || duration < 0.0
        || !stacks.is_finite() || stacks.fract() != 0.0
        || stacks < 0.0 || stacks > f64::from(i32::MAX)
    {
        return Err(runtime_error("invalid player aura refresh input"));
    }
    let instance = instance as i32;
    {
        let mut sim = borrow_state_mut(state)?;
        let expiration = if duration == 0.0 { 0.0 }
            else { sim.clock_elapsed().as_secs_f64() + duration };
        if !expiration.is_finite() {
            return Err(runtime_error("invalid player aura expiration"));
        }
        let aura = sim.player.buffs.iter_mut()
            .find(|aura| aura.aura_instance_id == instance)
            .ok_or_else(|| runtime_error("unknown player aura instance"))?;
        aura.duration = duration;
        aura.expiration_time = expiration;
        aura.applications = stacks as i32;
    }
    let unit = create_string(state, "player");
    state.push(unit);
    let info = create_table(state);
    state.push(info);
    let ids = create_table(state);
    state.push(ids);
    table_set(state, info, "isFullUpdate", Val::Bool(false));
    if let Val::Table(reference) = ids {
        table_set_num(state, reference, 1.0, Val::Num(f64::from(instance)));
    }
    table_set(state, info, "updatedAuraInstanceIDs", ids);
    state.pop();
    let result = (|| {
        let payload = crate::c_api::unit_aura_access::unit_aura_event_payload(state, info)?;
        state.push(payload);
        fire_named_event_state(state, "UNIT_AURA", &[unit, payload]);
        state.pop();
        Ok(0)
    })();
    state.pop();
    state.pop();
    result
}

"""
edit("src/lua_api/globals/admin_buffs.rs",anchor,refresh+anchor)
