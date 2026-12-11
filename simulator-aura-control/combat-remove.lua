-- Generic independent native group presentation control.
-- Each invocation is a fresh process. Addon-visible restricted values are never unwrapped.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
local root = CreateFrame("Frame", "AuraControlRoot", UIParent)
root:SetSize(250, 80)
root:SetPoint("CENTER")
root:Show()
local group = CreateFrame("ManagedAuraContainer", "AuraControlRootGroup", root, "CustomAuraContainerTemplate")
group:SetAllPoints(root)
group:SetUnit("player")
group:AddAuraGroup("control", "HELPFUL", {maxFrameCount=2})
group:Show()
A_Admin.SetManualClock(0)
A_Admin.SetInCombat(true)
assert(C_Secrets.ShouldAurasBeSecret(), "combat aura restriction not active")
A_Admin.AddBuff(19750, "Control Buff", 135907, 30, 3)
for i=1,10 do A_Admin.AdvanceTime(0.016) end
A_Admin.RemoveBuff(19750)
for i=1,10 do A_Admin.AdvanceTime(0.016) end
print("AURA_NATIVE_CONTROL_READY combat remove")
