"""Resolve only the two reviewed additive state conflicts from run 48927360257."""
from pathlib import Path
import subprocess, sys
root=Path(sys.argv[1])
expected={
"src/lua_api/state.rs": """            fixture_nameplate_units: Default::default(),
            fixture_nameplate_frames: Default::default(),
            fixture_nameplate_auras: Default::default(),
            #[cfg(feature = "client-retail")]
            nearest_target_world: None,
            #[cfg(feature = "client-retail")]
            nearest_target_list: None,
""",
"src/lua_api/state/sim_state.rs": """    // Explicit simulator scenario inputs, not production addon state.
    pub fixture_nameplate_units: std::collections::BTreeMap<String, TargetInfo>,
    pub fixture_nameplate_frames: std::collections::BTreeMap<String, u64>,
    pub fixture_nameplate_auras: HashMap<String, Vec<crate::lua_api::game_data::AuraInfo>>,
    #[cfg(feature = "client-retail")]
    pub nearest_target_world: Option<crate::lua_api::game_data::NearestTargetWorld>,
    #[cfg(feature = "client-retail")]
    pub(crate) nearest_target_list:
        Option<crate::lua_api::globals::targeting_verbs::nearest::NearestTargetList>,
"""
}
unmerged=subprocess.check_output(["git","-C",str(root),"diff","--name-only","--diff-filter=U"],text=True).splitlines()
assert set(unmerged)==set(expected),unmerged
for path, fields in expected.items():
    p=root/path
    s=p.read_text()
    conflict="<<<<<<< ours\n=======\n"+fields+">>>>>>> theirs\n"
    assert s.count(conflict)==1,path
    # Only the three nameplate fixture fields are additions made by the
    # validated aura patch. The nearest-target fields are unrelated context
    # from the newer upstream base, which the older base does not contain.
    retained=fields.split('    #[cfg(feature = "client-retail")]',1)[0]
    assert "fixture_nameplate_units" in retained
    assert "fixture_nameplate_frames" in retained
    assert "fixture_nameplate_auras" in retained
    assert "nearest_target_" not in retained
    s=s.replace(conflict,retained,1)
    assert not any(m in s for m in ("<<<<<<<",">>>>>>>","======="+"\n")),path
    assert "action_form_id" in s and "action_stealthed" in s,path
    p.write_text(s)
    subprocess.run(["git","-C",str(root),"add",path],check=True)
    print("RESOLVED_ADDITIVE_STATE",path)
