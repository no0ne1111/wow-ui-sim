"""Use the older base's existing aura builder signature, preserving all inputs."""
from pathlib import Path
import subprocess, sys
root=Path(sys.argv[1])
p=root/"src/lua_api/globals/admin.rs"
s=p.read_text()
old="""build_admin_aura(&sim, AdminAuraInput {
                spell_id, name, icon: AuraIcon::FileId(icon), duration: dur, stacks, is_helpful, dispel_type
            })"""
new="""build_admin_aura(&sim, spell_id, name, AuraIcon::FileId(icon), dur, stacks, is_helpful, dispel_type)"""
assert s.count(old)==1,"fixture aura builder call changed"
s=s.replace(old,new,1)
assert "AdminAuraInput" not in s
p.write_text(s)
subprocess.run(["git","-C",str(root),"add",str(p.relative_to(root))],check=True)
for path in ("src/lua_api/state.rs","src/lua_api/state/sim_state.rs"):
    source=(root/path).read_text()
    assert "nearest_target_world" not in source and "nearest_target_list" not in source,path
print("OLDER_BASE_AURA_BUILDER_COMPATIBLE")
