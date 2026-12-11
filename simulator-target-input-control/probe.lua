local H=assert(A_Admin)
local u="nameplate1"
local guid="Creature-0-0-0-0-910001-000001"
local root
local forbidden,blocked,targets,focuses,markers=0,0,0,0,0
local listener=CreateFrame("Frame")
for _,e in ipairs({"ADDON_ACTION_FORBIDDEN","ADDON_ACTION_BLOCKED","PLAYER_TARGET_CHANGED","PLAYER_FOCUS_CHANGED","RAID_TARGET_UPDATE"}) do
    listener:RegisterEvent(e)
end
listener:SetScript("OnEvent",function(_,event,source,verb)
    if event=="ADDON_ACTION_FORBIDDEN" then
        forbidden=forbidden+1
        print("TARGET_CONTROL FORBIDDEN "..tostring(source).." "..tostring(verb))
    elseif event=="ADDON_ACTION_BLOCKED" then
        blocked=blocked+1
        print("TARGET_CONTROL BLOCKED "..tostring(source).." "..tostring(verb))
    elseif event=="PLAYER_TARGET_CHANGED" then targets=targets+1
    elseif event=="PLAYER_FOCUS_CHANGED" then focuses=focuses+1
    else markers=markers+1 end
end)
local function ticks(n) for i=1,n do H.AdvanceTime(1/60) end end
local function snap(label)
    print(string.format("TARGET_CONTROL STATE %s secure=%s target=%s focus=%s marker=%s forbidden=%d blocked=%d targetEvents=%d focusEvents=%d markerEvents=%d",label,tostring(issecure and issecure()),tostring(C_NamePlate.GetNamePlateForUnit("target")==root),tostring(C_NamePlate.GetNamePlateForUnit("focus")==root),tostring(GetRaidTargetIndex(u)),forbidden,blocked,targets,focuses,markers))
end
H.SetInCombat(false)
H.ClearTarget()
H.ClearFocus()
H.SetManualClock(10)
ticks(600)
root=CreateFrame("Frame","TargetInputControlPlate",UIParent,"NamePlateScriptBaseTemplate")
root:SetSize(150,45)
root:SetPoint("TOPLEFT",UIParent,"TOPLEFT",40,-140)
H.FireEvent("NAME_PLATE_CREATED",root)
H.SetNameplateFixtureUnit(u,"Synthetic Training Dummy",guid,80,1,true,false,800,1000)
H.BindNameplateFixtureFrame(u,"TargetInputControlPlate")
root.namePlateUnitToken=u
root:Show()
H.FireEvent("NAME_PLATE_UNIT_ADDED",u)
assert(#C_NamePlate.GetNamePlates()==1 and C_NamePlate.GetNamePlateForUnit(u)==root)
assert(UnitGUID(u)==guid)
ticks(5)
snap("before")
local function selectHost() TargetUnit(u) end
pcall(selectHost)
snap("host_immediate")
ticks(600)
snap("host_after_ticks")
H.SetInCombat(true)
FocusUnit("target")
SetRaidTarget(u,8)
snap("host_combat")
H.SetInCombat(false)
H.ClearTarget()
H.ClearFocus()
if TargetInputSynthetic then
    -- Intentionally execute from a tainted addon function, preserving protection.
    TargetInputSynthetic.Select(u)
    snap("addon_select")
    H.SetInCombat(true)
    TargetInputSynthetic.Focus(u)
    TargetInputSynthetic.Mark(u,7)
    snap("addon_combat")
    H.SetInCombat(false)
end
H.ClearTarget()
H.ClearFocus()
H.FireEvent("NAME_PLATE_UNIT_REMOVED",u)
H.RemoveNameplateFixtureUnit(u)
root:Hide()
assert(#C_NamePlate.GetNamePlates()==0)
print("TARGET_CONTROL COMPLETE")
