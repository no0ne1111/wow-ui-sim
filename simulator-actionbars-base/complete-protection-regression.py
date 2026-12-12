"""Complete historical Retail anchor-protection regression expectations.
No runtime changes. Preserve original non-Retail assertions and add the reverse direction.
"""
from pathlib import Path
import subprocess, sys
root=Path(sys.argv[1])
p=root/"tests/protected_frame_enforcement.rs"
s=p.read_text()
before="    assert_eq!(offsets, \"10,-10|20,5|3,4|30,40\");\n    assert_eq!(blocked, \"ProtectedOffsetFrame:AdjustPointsOffset()|ProtectedOffsetFrame:SetPointsOffset()|AnchoredOffsetFrame:AdjustPointsOffset()|AnchoredOffsetFrame:SetPointsOffset()\");"
after="    // Retail protection flows from protected dependents to their anchor\n    // targets, not from a protected anchor target to an ordinary dependent.\n    // Keep the historical non-Retail behavior independently covered.\n    #[cfg(feature = \"client-retail\")]\n    {\n        assert_eq!(offsets, \"10,-10|20,5|30,40|30,40\");\n        assert_eq!(blocked, \"ProtectedOffsetFrame:AdjustPointsOffset()|ProtectedOffsetFrame:SetPointsOffset()\");\n    }\n    #[cfg(not(feature = \"client-retail\"))]\n    {\n        assert_eq!(offsets, \"10,-10|20,5|3,4|30,40\");\n        assert_eq!(blocked, \"ProtectedOffsetFrame:AdjustPointsOffset()|ProtectedOffsetFrame:SetPointsOffset()|AnchoredOffsetFrame:AdjustPointsOffset()|AnchoredOffsetFrame:SetPointsOffset()\");\n    }"
assert s.count(before)==1, "historical anchor offset assertion changed"
s=s.replace(before,after,1)
newtest="\n#[cfg(feature = \"client-retail\")]\n#[test]\nfn test_retail_protected_dependent_blocks_anchor_target_offsets() {\n    let env = env();\n    let (offsets, blocked): (String, String) = env\n        .eval(\n            r#\"\n            local blocked = {}\n            local listener = CreateFrame(\"Frame\")\n            listener:RegisterEvent(\"ADDON_ACTION_BLOCKED\")\n            listener:SetScript(\"OnEvent\", function(_, _, _, func)\n                blocked[#blocked + 1] = func\n            end)\n            local target = CreateFrame(\"Frame\", \"RetailOffsetTarget\", UIParent)\n            target:SetPoint(\"CENTER\", UIParent, \"CENTER\", 7, 8)\n            local dependent = CreateFrame(\"Frame\", \"RetailOffsetDependent\", UIParent)\n            dependent:SetPoint(\"CENTER\", target, \"CENTER\", 3, 4)\n            A_Admin.SetFrameProtected(\"RetailOffsetDependent\", true)\n            A_Admin.SetInCombat(true)\n            forceinsecure()\n            target:AdjustPointsOffset(2, 3)\n            target:SetPointsOffset(30, 40)\n            dependent:AdjustPointsOffset(2, 3)\n            dependent:SetPointsOffset(30, 40)\n            local _, _, _, x, y = target:GetPointByName(\"CENTER\")\n            local _, _, _, dx, dy = dependent:GetPointByName(\"CENTER\")\n            return x .. \",\" .. y .. \"|\" .. dx .. \",\" .. dy, table.concat(blocked, \"|\")\n            \"#,\n        )\n        .unwrap();\n    assert_eq!(offsets, \"7,8|3,4\");\n    assert_eq!(blocked, \"RetailOffsetTarget:AdjustPointsOffset()|RetailOffsetTarget:SetPointsOffset()|RetailOffsetDependent:AdjustPointsOffset()|RetailOffsetDependent:SetPointsOffset()\");\n}\n"
assert "fn test_retail_protected_dependent_blocks_anchor_target_offsets" not in s
p.write_text(s+newtest)
subprocess.run(["git","-C",str(root),"add",str(p.relative_to(root))],check=True)
print("HISTORICAL_RETAIL_ANCHOR_OFFSET_CONTRACT_COVERED")
