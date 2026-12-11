"""Classify known simulator-wide caches as shared; expose raw memory partitions.
Keep existing memory API cache semantics, frame allocation behavior and raw accounting.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old[:100],s.count(old))
    p.write_text(s.replace(old,new,1))

replace("src/lua_api/methods/frame_metatable.rs",
'''    let cinematic_model = cinematic_model
        && widget_type == WidgetType::PlayerModel''',
'''    // This cache and its method-table clones are shared by all widgets of the
    // type. Do not charge a simulator-wide cache to its first addon caller.
    crate::lua_api::memory_accounting::with_owner(state, None, |state| {
        shared_frame_metatable(
            state, base_mt_ref, widget_type, plain_wrath_message_frame,
            cinematic_model, model_scene_actor,
        )
    })
}

fn shared_frame_metatable(
    state: &mut LuaState,
    base_mt_ref: GcRef<Table>,
    widget_type: WidgetType,
    plain_wrath_message_frame: bool,
    cinematic_model: bool,
    model_scene_actor: bool,
) -> Val {
    let cinematic_model = cinematic_model
        && widget_type == WidgetType::PlayerModel''')
replace("src/lua_api/methods.rs",
'''    let cache = state.gc.alloc_table(Table::with_sizes(4096, 0));''',
'''    // The global frame-reference cache belongs to the simulator, not its
    // first caller. Keep the existing size and object lifetime.
    let cache = super::memory_accounting::with_owner(state, None, |state| {
        state.gc.alloc_table(Table::with_sizes(4096, 0))
    });''')
replace("src/lua_api/globals/real/performance_metrics.rs",
'''        .set_function("GetAccountedAddOnMemory", get_accounted_memory)?''',
'''        .set_function("GetAccountedAddOnMemory", get_accounted_memory)?
        .set_function("GetAccountedAddOnMemoryBreakdown", get_accounted_memory_breakdown)?''')
replace("src/lua_api/globals/real/performance_metrics.rs",
'''fn get_accounted_memory(state: &mut LuaState) -> LuaResult<u32> {''',
'''// All values are bytes in the simulator's accounted live-object storage.
 // The second and third values are nested subsets of the first, not additional
 // memory. The fourth is the non-backed-table remainder, and the fifth is
 // the global owner-0 bucket (not part of this addon).
fn get_accounted_memory_breakdown(state: &mut LuaState) -> LuaResult<u32> {
    let index = resolve_addon_index(state)?
        .filter(|&i| i < borrow_state(state).map_or(0, |sim| sim.addons.len()))
        .ok_or_else(|| runtime_error("unknown addon in A_Admin.GetAccountedAddOnMemoryBreakdown"))?;
    let samples = state.gc.memory_samples();
    if samples.is_empty() {
        return Err(runtime_error("accounted memory requires WOW_SIM_ACCOUNTED_MEMORY=1 at startup"));
    }
    let owner = index as u32 + 1;
    let raw = samples.get(&owner).map_or(0, |row| row.live_bytes);
    let shared = samples.get(&0).map_or(0, |row| row.live_bytes);
    let backed = state.gc.memory_backed_table_samples();
    let (tables, vacant) = backed.get(&owner).copied().unwrap_or_default();
    if vacant > tables || tables > raw {
        return Err(runtime_error("accounted memory partition inconsistent"));
    }
    for n in [raw, tables, vacant, raw - tables, shared] {
        state.push(Val::Num(n as f64));
    }
    Ok(5)
}

fn get_accounted_memory(state: &mut LuaState) -> LuaResult<u32> {''')

with (root/"src/lua_api/methods/frame_metatable.rs").open("a") as f:
    f.write(r'''
#[cfg(test)]
mod memory_pass3_tests {
    use super::*;
    use crate::lua_api::WowLuaEnv;
    use crate::lua_api::methods::{registry_get, registry_set};
    use rilua::LuaApiMut;

    #[test]
    fn memory_pass3_shared_widget_metatable_not_charged_to_first_caller() {
        let env = WowLuaEnv::new().expect("env");
        let mut lua = env.rilua_mut();
        let state = lua.state_mut();
        state.gc.enable_memory_accounting();
        registry_set(state, FRAME_MT_CACHE_KEY, Val::Nil);
        let Val::Table(base) = registry_get(state, "__rilua_frame_mt") else {
            panic!("missing frame metatable");
        };
        let owner = 1234;
        state.gc.set_memory_owner(owner);
        let before = state.gc.memory_samples();
        let first = frame_metatable_for_widget_type(
            state, base, WidgetType::Frame, false, false, false,
        );
        let after = state.gc.memory_samples();
        assert!(matches!(first, Val::Table(_)));
        assert_eq!(
            before.get(&owner).copied().unwrap_or_default().new_bytes,
            after.get(&owner).copied().unwrap_or_default().new_bytes,
            "shared metatable cache charged to first caller"
        );
        assert!(after.get(&0).unwrap().new_bytes > before.get(&0).unwrap().new_bytes);
        let second = frame_metatable_for_widget_type(
            state, base, WidgetType::Frame, false, false, false,
        );
        assert_eq!(first, second);
        let _owned = create_table(state);
        assert!(state.gc.memory_samples().get(&owner).unwrap().new_bytes > 0,
            "caller owner not restored");
    }
}
''')
with (root/"src/lua_api/methods.rs").open("a") as f:
    f.write(r'''
#[cfg(test)]
mod memory_pass3_tests {
    use super::*;
    use crate::lua_api::WowLuaEnv;
    use rilua::LuaApiMut;

    #[test]
    fn memory_pass3_global_frame_registry_is_shared() {
        let env = WowLuaEnv::new().expect("env");
        let mut lua = env.rilua_mut();
        let state = lua.state_mut();
        state.gc.enable_memory_accounting();
        let key = hot_metatable_key(state, metatable_idx::RILUA_FRAME_REFS);
        let registry = state.registry;
        let _ = state.gc.tables.get_mut(registry).unwrap()
            .raw_set(Val::Str(key), Val::Nil, &state.gc.string_arena);
        let owner = 1234;
        state.gc.set_memory_owner(owner);
        let before = state.gc.memory_samples();
        let first = frame_ref_cache(state);
        let after = state.gc.memory_samples();
        assert_eq!(first, frame_ref_cache(state));
        assert_eq!(
            before.get(&owner).copied().unwrap_or_default().new_bytes,
            after.get(&owner).copied().unwrap_or_default().new_bytes,
        );
        assert!(after.get(&0).unwrap().new_bytes > before.get(&0).unwrap().new_bytes);
        let _owned = create_table(state);
        assert!(state.gc.memory_samples().get(&owner).unwrap().new_bytes > 0);
    }

    #[test]
    fn memory_pass3_backed_table_partition_measures_vacant_hash_storage() {
        let env = WowLuaEnv::new().expect("env");
        let mut lua = env.rilua_mut();
        let state = lua.state_mut();
        state.gc.enable_memory_accounting();
        let owner = 1234;
        state.gc.set_memory_owner(owner);
        let frame = create_frame_table(state, 1, 1);
        let _normal = create_table(state);
        let raw = state.gc.memory_samples().get(&owner).unwrap().live_bytes;
        let (table, vacant) = state.gc.memory_backed_table_samples()[&owner];
        assert!(raw > table && table > vacant && vacant > 0);
        let _ = state.gc.tables.get_mut(frame).unwrap().raw_set(
            Val::Num(-1.0), Val::Bool(true), &state.gc.string_arena,
        );
        let (table_after, vacant_after) = state.gc.memory_backed_table_samples()[&owner];
        assert_eq!(table, table_after);
        assert!(vacant_after < vacant);
        assert_eq!(state.gc.memory_samples().get(&owner).unwrap().live_bytes, raw);
    }
}
''')
