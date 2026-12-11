#!/usr/bin/env python3
"""Host-driven nameplate unit/aura inputs for the pinned upstream simulator.

This is a test-only extension, not a 3D world renderer or an addon shim.
The real unit/aura query and event paths remain in use. A_Admin supplies
explicit per-unit state and binds existing native widget IDs to plate tokens.
No addon code or protected/secret-value checks are changed.
"""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
expected = "cc483ae0c72d643f5887f74fe564f55afaa381e4"
assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == expected

def edit(path, old, new):
    p = root / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old[:120], s.count(old))
    p.write_text(s.replace(old, new, 1))

edit("src/lua_api/state/sim_state.rs",
    "    pub enemy_pool: Vec<TargetInfo>,\n",
    """    pub enemy_pool: Vec<TargetInfo>,
    // Explicit simulator scenario inputs, not production addon state.
    pub fixture_nameplate_units: std::collections::BTreeMap<String, TargetInfo>,
    pub fixture_nameplate_frames: std::collections::BTreeMap<String, u64>,
    pub fixture_nameplate_auras: HashMap<String, Vec<crate::lua_api::game_data::AuraInfo>>,
    pub fixture_nameplate_cc_spells: HashSet<i32>,
""")
edit("src/lua_api/state.rs",
    "            enemy_pool: Vec::new(),\n",
    """            enemy_pool: Vec::new(),
            fixture_nameplate_units: Default::default(),
            fixture_nameplate_frames: Default::default(),
            fixture_nameplate_auras: Default::default(),
            fixture_nameplate_cc_spells: Default::default(),
""")
edit("src/lua_api/globals/group_queries.rs",
    "pub(crate) fn unit_exists_in_state(st: &crate::lua_api::state::SimState, unit: &str) -> bool {\n",
    """pub(crate) fn unit_exists_in_state(st: &crate::lua_api::state::SimState, unit: &str) -> bool {
    if st.fixture_nameplate_units.contains_key(unit) { return true; }
""")
edit("src/lua_api/globals/unit_misc.rs",
    'pub(crate) fn guid_for_unit(sim: &crate::lua_api::state::SimState, unit: &str) -> String {\n',
    """pub(crate) fn guid_for_unit(sim: &crate::lua_api::state::SimState, unit: &str) -> String {
    if let Some(unit) = sim.fixture_nameplate_units.get(unit) { return unit.guid.clone(); }
""")
edit("src/lua_api/globals/unit_misc.rs",
    """fn unit_name_for(state: &mut LuaState, unit: &str) -> String {
    let Ok(sim) = borrow_state(state) else {
        return "Unknown".to_string();
    };
""",
    """fn unit_name_for(state: &mut LuaState, unit: &str) -> String {
    let Ok(sim) = borrow_state(state) else {
        return "Unknown".to_string();
    };
    if let Some(unit) = sim.fixture_nameplate_units.get(unit) { return unit.name.clone(); }
""")
edit("src/lua_api/globals/group_queries.rs",
    """pub(crate) fn unit_name_for(state: &mut LuaState, unit: &str) -> LuaResult<String> {
    let name = {
        let st = borrow_state(state)?;
""",
    """pub(crate) fn unit_name_for(state: &mut LuaState, unit: &str) -> LuaResult<String> {
    let name = {
        let st = borrow_state(state)?;
        if let Some(unit) = st.fixture_nameplate_units.get(unit) { return Ok(unit.name.clone()); }
""")
edit("src/lua_api/globals/group_queries.rs",
    """    let level = {
        let st = borrow_state(state)?;
        match canonical_raid_player(&st, &unit) {
""",
    """    let level = {
        let st = borrow_state(state)?;
        match canonical_raid_player(&st, &unit) {
            other if st.fixture_nameplate_units.contains_key(other) => st.fixture_nameplate_units[other].level,
""")
edit("src/lua_api/globals/group_queries.rs",
    """    let class_index = {
        let st = borrow_state(state)?;
        match canonical_raid_player(&st, &unit) {
""",
    """    let class_index = {
        let st = borrow_state(state)?;
        match canonical_raid_player(&st, &unit) {
            other if st.fixture_nameplate_units.contains_key(other) => st.fixture_nameplate_units[other].class_index,
""")
edit("src/lua_api/globals/group_queries.rs",
    """fn is_friendly_unit(state: &mut LuaState, unit: &str) -> LuaResult<bool> {
    let st = borrow_state(state)?;
""",
    """fn is_friendly_unit(state: &mut LuaState, unit: &str) -> LuaResult<bool> {
    let st = borrow_state(state)?;
    if let Some(unit) = st.fixture_nameplate_units.get(unit) { return Ok(!unit.is_enemy || unit.reaction >= 4); }
""")
edit("src/lua_api/globals/group_queries.rs",
    """pub(crate) fn is_attackable_unit(state: &mut LuaState, unit: &str) -> LuaResult<bool> {
    let st = borrow_state(state)?;
""",
    """pub(crate) fn is_attackable_unit(state: &mut LuaState, unit: &str) -> LuaResult<bool> {
    let st = borrow_state(state)?;
    if let Some(unit) = st.fixture_nameplate_units.get(unit) { return Ok(unit.is_enemy || unit.reaction < 4); }
""")
edit("src/lua_api/globals/unit_probes.rs",
    "pub(crate) fn resolve_unit_is_player(sim: &SimState, token: &str) -> bool {\n",
    """pub(crate) fn resolve_unit_is_player(sim: &SimState, token: &str) -> bool {
    if let Some(unit) = sim.fixture_nameplate_units.get(token) { return unit.is_player; }
""")
edit("src/lua_api/globals/unit_stats.rs",
    "fn lookup_unit_stats(sim: &SimState, unit: &str) -> UnitStats {\n",
    """fn lookup_unit_stats(sim: &SimState, unit: &str) -> UnitStats {
    if let Some(unit) = sim.fixture_nameplate_units.get(unit) { return target_stats(unit); }
""")
edit("src/lua_api/globals/group_queries_relationships.rs",
    "fn is_unit_dead(st: &crate::lua_api::state::SimState, unit: &str) -> bool {\n",
    """fn is_unit_dead(st: &crate::lua_api::state::SimState, unit: &str) -> bool {
    if let Some(unit) = st.fixture_nameplate_units.get(unit) { return unit.health <= 0; }
""")
edit("src/lua_api/globals/group_queries_relationships.rs",
    "pub(crate) fn unit_is_connected_in_state(st: &SimState, unit: &str) -> bool {\n",
    """pub(crate) fn unit_is_connected_in_state(st: &SimState, unit: &str) -> bool {
    if st.fixture_nameplate_units.contains_key(unit) { return true; }
""")
# The target/focus snapshot uses the same supplied identity as the plate.
edit("src/lua_api/globals/targeting_verbs.rs",
    '        "focus" => st.current_focus.clone(),\n        other => resolve_party_token(&st, other).or_else(|| resolve_enemy_token(&st, other)),',
    '''        "focus" => st.current_focus.clone(),
        other => st.fixture_nameplate_units.get(other).cloned()
            .or_else(|| resolve_party_token(&st, other))
            .or_else(|| resolve_enemy_token(&st, other)),''')
edit("src/lua_api/globals/auras.rs",
    """    use super::unit_api::{parse_party_index, parse_raid_index};
    let party_index = parse_party_index(unit);
""",
    """    use super::unit_api::{parse_party_index, parse_raid_index};
    // Resolve fixture auras by the unit's GUID, including target/focus aliases.
    let fixture_guid = match unit {
        "target" => sim.current_target.as_ref().map(|u| u.guid.as_str()),
        "focus" => sim.current_focus.as_ref().map(|u| u.guid.as_str()),
        other => sim.fixture_nameplate_units.get(other).map(|u| u.guid.as_str()),
    };
    if let Some(guid) = fixture_guid {
        if let Some(auras) = sim.fixture_nameplate_auras.get(guid) {
            return matching_auras(auras, filter);
        }
    }
    let party_index = parse_party_index(unit);
""")
edit("src/c_api/aura_filter.rs", "    Important,\n    RaidPlayerDispellable,", "    Important,\n    CrowdControl,\n    RaidPlayerDispellable,")
edit("src/c_api/aura_filter.rs",
    "    unit_is_enemy: bool,\n}",
    "    unit_is_enemy: bool,\n    fixture_cc: Option<HashSet<i32>>,\n}")
edit("src/c_api/aura_filter.rs",
    """        Self {
            facts,
            unit_is_enemy,
        }
""",
    """        let fixture_cc = borrow_state(state).ok().and_then(|sim| {
            let guid = match unit {
                "target" => sim.current_target.as_ref().map(|u| u.guid.as_str()),
                "focus" => sim.current_focus.as_ref().map(|u| u.guid.as_str()),
                other => sim.fixture_nameplate_units.get(other).map(|u| u.guid.as_str()),
            };
            guid.filter(|guid| sim.fixture_nameplate_auras.contains_key(*guid))
                .map(|_| sim.fixture_nameplate_cc_spells.clone())
        });
        Self { facts, unit_is_enemy, fixture_cc }
""")
edit("src/c_api/aura_filter.rs",
    '        "IMPORTANT" if PATCH_12_1_0_FILTERS => FilterToken::Important,',
    '        "IMPORTANT" if PATCH_12_1_0_FILTERS => FilterToken::Important,\n        "CROWD_CONTROL" => FilterToken::CrowdControl,')
edit("src/c_api/aura_filter.rs",
    ".all(|term| token_matches(aura, term.token, context) != term.negated)",
    """.all(|term| {
                (term.token == FilterToken::CrowdControl && context.fixture_cc.is_none())
                    || token_matches(aura, term.token, context) != term.negated
            })""")
edit("src/c_api/aura_filter.rs",
    "        FilterToken::Important => context.facts.important_spell_ids.contains(&aura.spell_id),",
    """        FilterToken::Important => context.facts.important_spell_ids.contains(&aura.spell_id),
        FilterToken::CrowdControl => context.fixture_cc.as_ref().is_some_and(|ids| ids.contains(&aura.spell_id)),""")
edit("src/c_api/permanent_shims/c_nameplate.rs",
    "use crate::lua_api::methods::create_table;",
    "use crate::lua_api::methods::{borrow_state, create_table, frame_ref, table_set_num};\nuse crate::lua_bridge::FromStack;\nuse rilua::Val;")
edit("src/c_api/permanent_shims/c_nameplate.rs",
    """fn c_nameplate_get_nameplate_for_unit(_state: &mut LuaState) -> LuaResult<u32> {
    Ok(0)
}

fn c_nameplate_get_nameplates(state: &mut LuaState) -> LuaResult<u32> {
    let array = create_table(state);
    state.push(array);
    Ok(1)
}""",
    """fn c_nameplate_get_nameplate_for_unit(state: &mut LuaState) -> LuaResult<u32> {
    let unit = Option::<String>::from_stack(state, 1)?.unwrap_or_default();
    let id = {
        let sim = borrow_state(state)?;
        let token = match unit.as_str() {
            "target" | "focus" => {
                let snapshot = if unit == "target" { sim.current_target.as_ref() } else { sim.current_focus.as_ref() };
                snapshot.and_then(|snapshot| sim.fixture_nameplate_units.iter()
                    .find(|(_, u)| u.guid == snapshot.guid).map(|(token, _)| token.as_str()))
            }
            other => Some(other),
        };
        token.and_then(|token| sim.fixture_nameplate_frames.get(token).copied())
    };
    if let Some(id) = id {
        let frame = frame_ref(state, id)?;
        state.push(frame);
        return Ok(1);
    }
    Ok(0)
}

fn c_nameplate_get_nameplates(state: &mut LuaState) -> LuaResult<u32> {
    let ids: Vec<u64> = borrow_state(state)?.fixture_nameplate_frames.values().copied().collect();
    let array = create_table(state);
    state.push(array);
    if let Val::Table(reference) = array {
        for (index, id) in ids.into_iter().enumerate() {
            let frame = frame_ref(state, id)?;
            table_set_num(state, reference, (index + 1) as f64, frame);
        }
    }
    Ok(1)
}""")
edit("src/lua_api/globals/admin.rs",
    "fn register_targeting_party(b: TableBuilder) -> LuaResult<TableBuilder> {\n",
    """fn register_targeting_party(b: TableBuilder) -> LuaResult<TableBuilder> {
    let b = b
        .set_function("SetNameplateFixtureUnit", fixture_set_nameplate_unit)?
        .set_function("BindNameplateFixtureFrame", fixture_bind_nameplate_frame)?
        .set_function("RemoveNameplateFixtureUnit", fixture_remove_nameplate_unit)?
        .set_function("SetNameplateFixtureAura", fixture_set_nameplate_aura)?
        .set_function("RemoveNameplateFixtureAura", fixture_remove_nameplate_aura)?;
""")
edit("src/lua_api/globals/admin.rs",
    "fn register_world(b: TableBuilder) -> LuaResult<TableBuilder> {",
    '''// Host input only. These methods do not call addon internals, alter
// permissions or change the native aura presentation implementation.
fn fixture_nameplate_token(state: &LuaState) -> LuaResult<String> {
    let token = String::from_stack(state, 1)?;
    let index = token.strip_prefix("nameplate").and_then(|s| s.parse::<u32>().ok());
    if !index.is_some_and(|n| (1..=40).contains(&n)) {
        return Err(rilua::runtime_error("expected nameplate1 through nameplate40"));
    }
    Ok(token)
}

fn fixture_set_nameplate_unit(state: &mut LuaState) -> LuaResult<u32> {
    let token = fixture_nameplate_token(state)?;
    let name = String::from_stack(state, 2)?;
    let guid = String::from_stack(state, 3)?;
    let level = i32::from_stack(state, 4)?;
    let class = i32::from_stack(state, 5)?;
    let enemy = bool::from_stack(state, 6)?;
    let player = bool::from_stack(state, 7)?;
    let health = i32::from_stack(state, 8)?;
    let maximum = i32::from_stack(state, 9)?;
    let mut sim = borrow_state_mut(state)?;
    if guid.is_empty() || maximum <= 0 || health < 0 || health > maximum
        || sim.fixture_nameplate_units.iter().any(|(t,u)| t != &token && u.guid == guid) {
        return Err(rilua::runtime_error("invalid or duplicate nameplate fixture identity"));
    }
    if sim.fixture_nameplate_units.get(&token).is_some_and(|u| u.guid != guid) {
        return Err(rilua::runtime_error("remove prior fixture unit before replacing identity"));
    }
    let mut unit = super::admin_party_target_helpers::make_target_info(&token, &name, level, class, enemy);
    unit.guid = guid.clone();
    unit.is_player = player;
    unit.health = health;
    unit.health_max = maximum;
    sim.fixture_nameplate_auras.entry(guid).or_default();
    sim.fixture_nameplate_units.insert(token, unit);
    Ok(0)
}

fn fixture_bind_nameplate_frame(state: &mut LuaState) -> LuaResult<u32> {
    let token = fixture_nameplate_token(state)?;
    let name = String::from_stack(state, 2)?;
    let mut sim = borrow_state_mut(state)?;
    if !sim.fixture_nameplate_units.contains_key(&token) {
        return Err(rilua::runtime_error("unknown nameplate fixture unit"));
    }
    let id = sim.widgets.get_id_by_name(&name)
        .ok_or_else(|| rilua::runtime_error("unknown nameplate fixture frame"))?;
    if sim.fixture_nameplate_frames.iter().any(|(t,existing)| t != &token && *existing == id) {
        return Err(rilua::runtime_error("frame already bound to another nameplate"));
    }
    sim.fixture_nameplate_frames.insert(token, id);
    Ok(0)
}

fn fixture_remove_nameplate_unit(state: &mut LuaState) -> LuaResult<u32> {
    let token = fixture_nameplate_token(state)?;
    let mut sim = borrow_state_mut(state)?;
    sim.fixture_nameplate_frames.remove(&token);
    if let Some(unit) = sim.fixture_nameplate_units.remove(&token) {
        sim.fixture_nameplate_auras.remove(&unit.guid);
    }
    Ok(0)
}

fn fixture_fire_aura(state: &mut LuaState, unit: &str, change: Option<(&AuraInfo, bool)>, removed: Option<i32>, full: bool) -> LuaResult<()> {
    use crate::lua_api::methods::{create_string, create_table, table_set, table_set_num};
    use crate::lua_api::script_helpers::fire_named_event_state;
    use rilua::Val;
    let unit_value = create_string(state, unit);
    let payload = if full {
        crate::c_api::unit_aura_access::full_update_payload(state, unit)?
    } else {
        let info = create_table(state);
        state.push(info);
        table_set(state, info, "isFullUpdate", Val::Bool(false));
        let list = create_table(state);
        if let Val::Table(reference) = list {
            if let Some((aura, added)) = change {
                let value = if added {
                    super::auras::build_aura_table(state, aura, unit)
                } else {
                    Val::Num(f64::from(aura.aura_instance_id))
                };
                table_set_num(state, reference, 1.0, value);
                table_set(state, info, if added { "addedAuras" } else { "updatedAuraInstanceIDs" }, list);
            } else if let Some(id) = removed {
                table_set_num(state, reference, 1.0, Val::Num(f64::from(id)));
                table_set(state, info, "removedAuraInstanceIDs", list);
            }
        }
        let published = crate::c_api::unit_aura_access::unit_aura_event_payload(state, info);
        state.pop();
        published?
    };
    // Same native UNIT_AURA secrecy policy and dispatch path as AddBuff.
    fire_named_event_state(state, "UNIT_AURA", &[unit_value, payload]);
    Ok(())
}

fn fixture_set_nameplate_aura(state: &mut LuaState) -> LuaResult<u32> {
    let unit = fixture_nameplate_token(state)?;
    let instance = i32::from_stack(state, 2)?;
    let spell = i32::from_stack(state, 3)?;
    let name = String::from_stack(state, 4)?;
    let icon = i32::from_stack(state, 5)?;
    let duration = f64::from_stack(state, 6)?;
    let stacks = i32::from_stack(state, 7)?;
    let helpful = bool::from_stack(state, 8)?;
    let caster = String::from_stack(state, 9)?;
    let dispel = Option::<String>::from_stack(state, 10)?;
    let cc = bool::from_stack(state, 11)?;
    let important = bool::from_stack(state, 12)?;
    let full = Option::<bool>::from_stack(state, 13)?.unwrap_or(false);
    if instance <= 0 || spell <= 0 || !duration.is_finite() || duration < 0.0 || stacks < 0 {
        return Err(rilua::runtime_error("invalid nameplate aura fixture"));
    }
    let (aura, added) = {
        let mut sim = borrow_state_mut(state)?;
        let guid = sim.fixture_nameplate_units.get(&unit)
            .ok_or_else(|| rilua::runtime_error("unknown nameplate fixture unit"))?.guid.clone();
        let mut aura = build_admin_aura(&sim, spell, name, AuraIcon::FileId(icon), duration, stacks, helpful, dispel);
        aura.aura_instance_id = instance;
        aura.source_unit = caster.clone();
        aura.is_from_player_or_player_pet = caster == "player" || caster == "pet";
        if cc { sim.fixture_nameplate_cc_spells.insert(spell); }
        if important { sim.aura_filter_facts.important_spell_ids.insert(spell); }
        let auras = sim.fixture_nameplate_auras.entry(guid).or_default();
        let added = if let Some(existing) = auras.iter_mut().find(|a| a.aura_instance_id == instance) {
            *existing = aura.clone(); false
        } else {
            auras.push(aura.clone()); true
        };
        (aura, added)
    };
    fixture_fire_aura(state, &unit, Some((&aura, added)), None, full)?;
    Ok(0)
}

fn fixture_remove_nameplate_aura(state: &mut LuaState) -> LuaResult<u32> {
    let unit = fixture_nameplate_token(state)?;
    let instance = i32::from_stack(state, 2)?;
    let full = Option::<bool>::from_stack(state, 3)?.unwrap_or(false);
    let changed = {
        let mut sim = borrow_state_mut(state)?;
        let guid = sim.fixture_nameplate_units.get(&unit)
            .ok_or_else(|| rilua::runtime_error("unknown nameplate fixture unit"))?.guid.clone();
        let auras = sim.fixture_nameplate_auras.entry(guid).or_default();
        let before = auras.len();
        auras.retain(|a| a.aura_instance_id != instance);
        before != auras.len()
    };
    if changed { fixture_fire_aura(state, &unit, None, Some(instance), full)?; }
    Ok(0)
}

fn register_world(b: TableBuilder) -> LuaResult<TableBuilder> {''')

# Retail bulk and indexed queries formerly reduced filter strings to polarity.
# For the nameplate fixture, route both through the existing full matcher
# used by the native instance enumeration; retain all native access checks.
edit("src/lua_api/globals/auras.rs",
    '''    let filter_str = Option::<String>::from_stack(state, 2)?.unwrap_or_default();
    let auras = collect_visible_unit_auras(state, &unit, filter_from_str(&filter_str));
    let table = create_table(state);''',
    '''    let filter_str = Option::<String>::from_stack(state, 2)?.unwrap_or_default();
    #[cfg(feature = "aura-instance-enumeration")]
    let auras = if fixture_aura_unit(state, &unit) {
        collect_filtered_unit_auras(state, &unit, &filter_str)
    } else {
        collect_visible_unit_auras(state, &unit, filter_from_str(&filter_str))
    };
    #[cfg(not(feature = "aura-instance-enumeration"))]
    let auras = collect_visible_unit_auras(state, &unit, filter_from_str(&filter_str));
    let table = create_table(state);''')
edit("src/lua_api/globals/auras.rs",
    "fn get_unit_auras(state: &mut LuaState) -> LuaResult<u32> {",
    '''#[cfg(feature = "aura-instance-enumeration")]
pub(crate) fn fixture_aura_unit(state: &LuaState, unit: &str) -> bool {
    borrow_state(state).ok().is_some_and(|sim| {
        let guid = match unit {
            "target" => sim.current_target.as_ref().map(|u| u.guid.as_str()),
            "focus" => sim.current_focus.as_ref().map(|u| u.guid.as_str()),
            other => sim.fixture_nameplate_units.get(other).map(|u| u.guid.as_str()),
        };
        guid.is_some_and(|id| sim.fixture_nameplate_auras.contains_key(id))
    })
}

#[cfg(feature = "aura-instance-enumeration")]
pub(crate) fn push_fixture_aura_at_index(
    state: &mut LuaState, unit: &str, filter: &str, index: i32,
) -> LuaResult<()> {
    let auras = collect_filtered_unit_auras(state, unit, filter);
    push_aura_at_index(state, &auras, unit, index)
}

fn get_unit_auras(state: &mut LuaState) -> LuaResult<u32> {''')
edit("src/c_api/c_unit_aura_index_queries.rs",
    '''    push_aura_at_filtered_index(state, &unit, filter_from_str(&filter), index)?;
    Ok(1)''',
    '''    #[cfg(feature = "aura-instance-enumeration")]
    if crate::lua_api::globals::auras::fixture_aura_unit(state, &unit) {
        crate::lua_api::globals::auras::push_fixture_aura_at_index(state, &unit, &filter, index)?;
        return Ok(1);
    }
    push_aura_at_filtered_index(state, &unit, filter_from_str(&filter), index)?;
    Ok(1)''')
subprocess.run(["git", "-C", str(root), "diff", "--check"], check=True)
