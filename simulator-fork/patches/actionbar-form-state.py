#!/usr/bin/env python3
"""Bounded retail action-bar state repair on the exact pinned upstream.
Sources: Blizzard ActionBarController; Warcraft Wiki GetBonusBarOffset,
GetShapeshiftFormID, Macro conditionals and SecureStateDriver. Host transition
ordering is inferred; no native spell/aura lifecycle or client-timing claim.
Fail closed on unexpected upstream/anchor changes.
"""
from pathlib import Path
import subprocess, sys
root=Path(sys.argv[1])
expected="cc483ae0c72d643f5887f74fe564f55afaa381e4"
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==expected
assert not subprocess.check_output(["git","-C",str(root),"status","--porcelain"],text=True).strip()
edits=[
  [
    "src/lua_api/state/sim_state.rs",
    "    pub bonus_bar_index: i32,\n",
    "    pub bonus_bar_index: i32,\n    // Host-provided retail player form/stealth state, independent of the action page.\n    pub action_form_id: Option<i32>,\n    pub action_stealthed: bool,\n"
  ],
  [
    "src/lua_api/state.rs",
    "            bonus_bar_index: 0,\n",
    "            bonus_bar_index: 0,\n            action_form_id: None,\n            action_stealthed: false,\n"
  ],
  [
    "src/lua_api/state/sim_state.rs",
    "    pub(crate) fn select_form_power(&mut self) {",
    "    // A native form cast updates the same host state that the action bar queries.\n    // These are the bounded Retail forms represented by the existing roster.\n    #[cfg(feature = \"client-retail\")]\n    pub(crate) fn sync_action_form_state(&mut self) -> (bool, bool) {\n        let old_bonus = (self.has_bonus_action_bar, self.bonus_bar_index);\n        let old_stealth = self.action_stealthed;\n        let spell = self.shapeshift_forms.iter().find(|f| f.is_active).map(|f| f.spell_id);\n        let (form_id, offset, stealth) = match (self.player.class_index, spell) {\n            (11, Some(768)) => (Some(1), 1, false),\n            (11, Some(5487 | 9634)) => (Some(5), 3, false),\n            (11, Some(783)) => (Some(3), 0, false),\n            (4, Some(1784)) => (Some(30), 1, true),\n            (11 | 4, _) => (None, 0, false),\n            _ => return (false, false),\n        };\n        self.action_form_id = form_id;\n        self.action_stealthed = stealth;\n        self.has_bonus_action_bar = offset != 0;\n        self.bonus_bar_index = if offset == 0 { 0 } else { 6 + offset };\n        (old_bonus != (self.has_bonus_action_bar, self.bonus_bar_index),\n         old_stealth != self.action_stealthed)\n    }\n\n    pub(crate) fn select_form_power(&mut self) {"
  ],
  [
    "src/lua_api/state/sim_state.rs",
    "        self.shapeshift_forms = forms;\n        self.shapeshift_cooldowns.clear();",
    "        self.shapeshift_forms = forms;\n        self.shapeshift_cooldowns.clear();\n        #[cfg(feature = \"client-retail\")]\n        {\n            self.action_form_id = None;\n            self.action_stealthed = false;\n            self.has_bonus_action_bar = false;\n            self.bonus_bar_index = 0;\n        }"
  ],
  [
    "src/lua_api/globals/movement_probes.rs",
    "fn is_stealthed(state: &mut LuaState) -> LuaResult<u32> {\n    let _ = borrow_state(state)?;\n    state.push(Val::Bool(false));",
    "fn is_stealthed(state: &mut LuaState) -> LuaResult<u32> {\n    let stealthed = borrow_state(state)?.action_stealthed;\n    state.push(Val::Bool(stealthed));"
  ],
  [
    "src/lua_api/globals/social_probes.rs",
    "fn get_shapeshift_form_id(state: &mut LuaState) -> LuaResult<u32> {\n    state.push(Val::Nil);",
    "fn get_shapeshift_form_id(state: &mut LuaState) -> LuaResult<u32> {\n    let form = borrow_state(state)?.action_form_id;\n    state.push(form.map_or(Val::Nil, |id| Val::Num(f64::from(id))));"
  ],
  [
    "src/lua_api/globals/security/cmd_option.rs",
    "        \"nocombat\" => !sim.player.in_combat,",
    "        \"nocombat\" => !sim.player.in_combat,\n        \"stealth\" => sim.action_stealthed,\n        \"nostealth\" => !sim.action_stealthed,\n        \"form\" | \"stance\" => form_condition_matches(argument, sim),\n        \"noform\" | \"nostance\" => !form_condition_matches(argument, sim),\n        \"bar\" | \"actionbar\" => numeric_condition_matches(argument, sim.action_bar_page as i32, false),\n        \"nobar\" | \"noactionbar\" => !numeric_condition_matches(argument, sim.action_bar_page as i32, false),\n        \"bonusbar\" => bonus_bar_condition_matches(argument, sim),\n        \"nobonusbar\" => !bonus_bar_condition_matches(argument, sim),"
  ],
  [
    "src/lua_api/globals/security/cmd_option.rs",
    "fn modifier_condition_matches(\n",
    "// The form/stance conditional compares the active bar index, not its DBC form ID.\nfn form_condition_matches(argument: &str, sim: &crate::lua_api::SimState) -> bool {\n    let active = sim.shapeshift_forms.iter().position(|f| f.is_active)\n        .map_or(0, |i| (i + 1) as i32);\n    numeric_condition_matches(argument, active, active != 0)\n}\nfn bonus_bar_condition_matches(argument: &str, sim: &crate::lua_api::SimState) -> bool {\n    sim.has_bonus_action_bar && numeric_condition_matches(argument, sim.bonus_bar_index - 6, true)\n}\nfn numeric_condition_matches(argument: &str, actual: i32, empty: bool) -> bool {\n    if argument.is_empty() { return empty; }\n    argument.split('/').any(|part| part.trim().parse::<i32>().ok() == Some(actual))\n}\n\nfn modifier_condition_matches(\n"
  ],
  [
    "src/lua_api/globals/real/shapeshift.rs",
    "    let updated = {\n        let mut sim = borrow_state_mut(state)?;",
    "    let (bonus_changed, stealth_changed) = {\n        let mut sim = borrow_state_mut(state)?;"
  ],
  [
    "src/lua_api/globals/real/shapeshift.rs",
    "        sim.select_form_power();\n        true\n    };\n    if updated {\n        fire_named_event_state(state, \"UPDATE_SHAPESHIFT_FORM\", &[]);\n        let player = crate::lua_api::methods::create_string(state, \"player\");\n        fire_named_event_state(state, \"UNIT_DISPLAYPOWER\", &[player]);\n    }\n    Ok(0)\n}",
    "        sim.select_form_power();\n        #[cfg(feature = \"client-retail\")]\n        { sim.sync_action_form_state() }\n        #[cfg(not(feature = \"client-retail\"))]\n        { (false, false) }\n    };\n    fire_named_event_state(state, \"UPDATE_SHAPESHIFT_FORM\", &[]);\n    let player = crate::lua_api::methods::create_string(state, \"player\");\n    fire_named_event_state(state, \"UNIT_DISPLAYPOWER\", &[player]);\n    if bonus_changed { fire_named_event_state(state, \"UPDATE_BONUS_ACTIONBAR\", &[]); }\n    if stealth_changed { fire_named_event_state(state, \"UPDATE_STEALTH\", &[]); }\n    Ok(0)\n}"
  ],
  [
    "src/lua_api/globals/real/shapeshift.rs",
    "fn cancel_shapeshift_form(state: &mut LuaState) -> LuaResult<u32> {\n    {",
    "fn cancel_shapeshift_form(state: &mut LuaState) -> LuaResult<u32> {\n    let (bonus_changed, stealth_changed) = {"
  ],
  [
    "src/lua_api/globals/real/shapeshift.rs",
    "        form.is_active = false;\n        sim.select_form_power();\n    }\n    fire_named_event_state(state, \"UPDATE_SHAPESHIFT_FORM\", &[]);\n    let player = create_string(state, \"player\");\n    fire_named_event_state(state, \"UNIT_DISPLAYPOWER\", &[player]);\n    Ok(0)\n}",
    "        form.is_active = false;\n        sim.select_form_power();\n        sim.sync_action_form_state()\n    };\n    fire_named_event_state(state, \"UPDATE_SHAPESHIFT_FORM\", &[]);\n    let player = create_string(state, \"player\");\n    fire_named_event_state(state, \"UNIT_DISPLAYPOWER\", &[player]);\n    if bonus_changed { fire_named_event_state(state, \"UPDATE_BONUS_ACTIONBAR\", &[]); }\n    if stealth_changed { fire_named_event_state(state, \"UPDATE_STEALTH\", &[]); }\n    Ok(0)\n}"
  ],
  [
    "src/lua_api/globals/admin.rs",
    "fn register_action_bars_and_bags(b: TableBuilder) -> LuaResult<TableBuilder> {\n",
    "fn register_action_bars_and_bags(b: TableBuilder) -> LuaResult<TableBuilder> {\n    #[cfg(feature = \"client-retail\")]\n    let b = b.set_function(\"SetActionBarFormState\", set_action_bar_form_state)?;\n"
  ],
  [
    "src/lua_api/globals/admin.rs",
    "fn register_mail_admin(b: TableBuilder) -> LuaResult<TableBuilder> {",
    "// Scenario input: the host supplies the state observed after a spell/form transition.\n // No addon attributes, frame scripts, timers, or page drivers are written here.\n#[cfg(feature = \"client-retail\")]\nfn set_action_bar_form_state(state: &mut LuaState) -> LuaResult<u32> {\n    use super::state_backed_queries::dispatch_event_now;\n    let index = i32::from_stack(state, 1)?;\n    let form_id = i32::from_stack(state, 2)?;\n    let offset = i32::from_stack(state, 3)?;\n    let stealth = bool::from_stack(state, 4)?;\n    let (form_changed, bonus_changed, stealth_changed) = {\n        let mut sim = borrow_state_mut(state)?;\n        if index < 0 || index as usize > sim.shapeshift_forms.len()\n            || form_id < 0 || (index == 0) != (form_id == 0)\n            || !(0..=5).contains(&offset) {\n            return Err(rilua::runtime_error(\"invalid action-bar form observation\"));\n        }\n        let old_index = sim.shapeshift_forms.iter().position(|f| f.is_active)\n            .map_or(0, |i| (i + 1) as i32);\n        let id = (form_id != 0).then_some(form_id);\n        let bonus_index = if offset == 0 { 0 } else { 6 + offset };\n        let form_changed = old_index != index || sim.action_form_id != id;\n        let bonus_changed = (sim.has_bonus_action_bar, sim.bonus_bar_index)\n            != (offset != 0, bonus_index);\n        let stealth_changed = sim.action_stealthed != stealth;\n        for (i, form) in sim.shapeshift_forms.iter_mut().enumerate() {\n            form.is_active = (i + 1) as i32 == index;\n        }\n        sim.action_form_id = id;\n        sim.action_stealthed = stealth;\n        sim.has_bonus_action_bar = offset != 0;\n        sim.bonus_bar_index = bonus_index;\n        if form_changed { sim.select_form_power(); }\n        (form_changed, bonus_changed, stealth_changed)\n    };\n    if form_changed {\n        dispatch_event_now(state, \"UPDATE_SHAPESHIFT_FORM\", &[])?;\n        let player = Val::Str(state.gc.intern_string(b\"player\"));\n        dispatch_event_now(state, \"UNIT_DISPLAYPOWER\", &[player])?;\n    }\n    if bonus_changed { dispatch_event_now(state, \"UPDATE_BONUS_ACTIONBAR\", &[])?; }\n    if stealth_changed { dispatch_event_now(state, \"UPDATE_STEALTH\", &[])?; }\n    Ok(0)\n}\n\nfn register_mail_admin(b: TableBuilder) -> LuaResult<TableBuilder> {"
  ]
]
for path, before, after in edits:
    p=root/path
    text=p.read_text()
    assert text.count(before)==1, (path,before[:100])
    p.write_text(text.replace(before,after,1))
subprocess.run(["git","-C",str(root),"diff","--check"],check=True)
