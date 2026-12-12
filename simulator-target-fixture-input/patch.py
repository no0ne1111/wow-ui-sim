"""Simulator-only fixture player inputs; preserve all game-facing protection."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(path,old,new):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1,(path,old[:100],s.count(old))
    p.write_text(s.replace(old,new,1))

replace("src/lua_api/globals/targeting_verbs.rs",
    "fn sync_target_frame_visibility(state: &mut LuaState) -> LuaResult<()> {",
    "pub(super) fn sync_target_frame_visibility(state: &mut LuaState) -> LuaResult<()> {")
replace("src/lua_api/globals/admin.rs",
'''    pub(super) fn register(b: TableBuilder) -> LuaResult<TableBuilder> {
        b.set_function("SetNameplateFixtureUnit",set_unit)?''',
'''    // Explicit simulator inputs, like existing A_Admin.SetTarget, rather
    // than protected WoW addon actions. Resolve only existing fixture units.
    fn selected_fixture(state: &LuaState) -> LuaResult<crate::lua_api::game_data::TargetInfo> {
        let t = token(state)?;
        borrow_state(state)?.fixture_nameplate_units.get(&t).cloned()
            .ok_or_else(|| rilua::runtime_error("unknown fixture unit"))
    }

    fn select_fixture_target(state: &mut LuaState) -> LuaResult<u32> {
        let unit = selected_fixture(state)?;
        crate::lua_api::globals::targeting_verbs::replace_target(
            &mut *borrow_state_mut(state)?, Some(unit));
        crate::lua_api::globals::state_backed_queries::dispatch_event_now(
            state, "PLAYER_TARGET_CHANGED", &[])?;
        crate::lua_api::globals::targeting_verbs::sync_target_frame_visibility(state)?;
        Ok(0)
    }

    fn select_fixture_focus(state: &mut LuaState) -> LuaResult<u32> {
        let unit = selected_fixture(state)?;
        borrow_state_mut(state)?.current_focus = Some(unit);
        crate::lua_api::globals::state_backed_queries::dispatch_event_now(
            state, "PLAYER_FOCUS_CHANGED", &[])?;
        Ok(0)
    }

    fn mark_fixture(state: &mut LuaState) -> LuaResult<u32> {
        let unit = selected_fixture(state)?;
        let icon = integer(state, 2, 0)?;
        if icon > 8 {
            return Err(rilua::runtime_error("invalid fixture raid marker"));
        }
        {
            let mut sim = borrow_state_mut(state)?;
            let icons = &mut sim.unit_raid_target_icons;
            icons.retain(|guid, assigned| guid != &unit.guid && *assigned != icon as u8);
            if icon != 0 { icons.insert(unit.guid, icon as u8); }
        }
        crate::lua_api::globals::state_backed_queries::dispatch_event_now(
            state, "RAID_TARGET_UPDATE", &[])?;
        Ok(0)
    }

    pub(super) fn register(b: TableBuilder) -> LuaResult<TableBuilder> {
        b.set_function("SelectNameplateFixtureTarget",select_fixture_target)?
         .set_function("SelectNameplateFixtureFocus",select_fixture_focus)?
         .set_function("SetNameplateFixtureRaidMarker",mark_fixture)?
         .set_function("SetNameplateFixtureUnit",set_unit)?''')
