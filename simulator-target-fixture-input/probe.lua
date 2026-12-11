local H=assert(A_Admin)
local C=assert(FixtureHostSynthetic)
local E=Enum.AddOnProfilerMetric
local P=C_AddOnProfiler
local u="nameplate1"
local guid="Creature-0-0-0-0-910001-000001"
local function ticks(n) for i=1,n do H.AdvanceTime(1/60) end end
H.SetInCombat(false)
H.ClearTarget()
H.ClearFocus()
H.SetManualClock(10)
ticks(600)
local root=CreateFrame("Frame","FixtureHostControlPlate",UIParent,"NamePlateScriptBaseTemplate")
root:SetSize(150,45);root:SetPoint("TOPLEFT",UIParent,"TOPLEFT",40,-140)
H.FireEvent("NAME_PLATE_CREATED",root)
H.SetNameplateFixtureUnit(u,"Synthetic Training Dummy",guid,80,1,true,false,800,1000)
H.BindNameplateFixtureFrame(u,"FixtureHostControlPlate")
root.namePlateUnitToken=u
root:Show()
H.FireEvent("NAME_PLATE_UNIT_ADDED",u)
assert(#C_NamePlate.GetNamePlates()==1 and C_NamePlate.GetNamePlateForUnit(u)==root)
assert(UnitGUID(u)==guid)
ticks(5)
assert((type(H.SelectNameplateFixtureTarget)=="function")==FIXTURE_EXPECT_HOST)
local function noalias(alias) assert(C_NamePlate.GetNamePlateForUnit(alias)==nil) end
local function alias(alias) assert(C_NamePlate.GetNamePlateForUnit(alias)==root,alias.." fixture mismatch") end
local before=C.forbidden
C.BlockedTarget(u)
noalias("target")
assert(C.forbidden==before+1)
if FIXTURE_EXPECT_HOST then
    -- Do not reset taint here. Host inputs use the established simulator
    -- dispatch route and must not grant access to ordinary protected actions.
    local count=C.target
    local own=C.own
    H.SelectNameplateFixtureTarget(u)
    alias("target")
    assert(C.target==count+1 and C.own>own)
    ticks(1)
    local targetMs=P.GetAddOnMetric("FixtureHostSynthetic",E.LastTime)
    print("FIXTURE_HOST TARGET_MS "..targetMs)
    assert(targetMs>0,"host target event CPU not attributed")
    H.SetInCombat(true)
    before=C.forbidden
    C.BlockedFocus(u)
    C.BlockedMarker(u)
    assert(C.forbidden==before+2)
    noalias("focus")
    assert(GetRaidTargetIndex(u)==nil)
    local fc,mc=C.focus,C.marker
    H.SelectNameplateFixtureFocus(u)
    alias("focus")
    H.SetNameplateFixtureRaidMarker(u,8)
    assert(GetRaidTargetIndex(u)==8 and GetRaidTargetIndex("target")==8 and GetRaidTargetIndex("focus")==8)
    assert(C.focus==fc+1 and C.marker==mc+1)
    ticks(1)
    local focusMs=P.GetAddOnMetric("FixtureHostSynthetic",E.LastTime)
    print("FIXTURE_HOST FOCUS_MARKER_MS "..focusMs)
    assert(focusMs>0,"host focus/marker CPU not attributed")
    before=C.forbidden
    C.BlockedMarker(u)
    assert(C.forbidden==before+1 and GetRaidTargetIndex(u)==8)
    assert(not pcall(H.SelectNameplateFixtureTarget,"player"))
    assert(not pcall(H.SelectNameplateFixtureFocus,"nameplate2"))
    assert(not pcall(H.SetNameplateFixtureRaidMarker,u,9))
    alias("target");alias("focus")
    assert(GetRaidTargetIndex(u)==8)
    H.SetNameplateFixtureRaidMarker(u,0)
    assert(GetRaidTargetIndex(u)==nil)
    H.SetInCombat(false)
else
    H.SetInCombat(true)
    before=C.forbidden
    C.BlockedFocus(u);C.BlockedMarker(u)
    assert(C.forbidden==before+2)
    noalias("focus")
    assert(GetRaidTargetIndex(u)==nil)
    H.SetInCombat(false)
end
H.ClearTarget();H.ClearFocus()
H.FireEvent("NAME_PLATE_UNIT_REMOVED",u)
H.RemoveNameplateFixtureUnit(u)
root:Hide()
assert(#C_NamePlate.GetNamePlates()==0)
print("FIXTURE_HOST COMPLETE "..(FIXTURE_EXPECT_HOST and "candidate" or "previous"))
