-- Explicit host-driven world inputs; real Blizzard driver consumes normal event dispatch.
-- This does not implement a 3D world or automatically generate its events.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
A_Admin.SetManualClock(10)
C_CVar.SetCVarBitfield(NamePlateConstants.ENEMY_NPC_AURA_DISPLAY_CVAR,Enum.NamePlateEnemyNpcAuraDisplay.Debuffs,true)
C_CVar.SetCVar(NamePlateConstants.SHOW_ALL_PERSONAL_AURAS_CVAR,"1")
C_CVar.SetCVar(NamePlateConstants.SIMPLIFIED_TYPES_CVAR,"0")
assert(NamePlateDriverFrame:IsEventRegistered("NAME_PLATE_CREATED"))
assert(NamePlateDriverFrame:IsEventRegistered("NAME_PLATE_UNIT_ADDED"))
assert(NamePlateDriverFrame:IsEventRegistered("NAME_PLATE_UNIT_REMOVED"))
local roots,active,gens={}, {}, {}
local events={created=0,added=0,removed=0,entered=0,left=0}
local listener=CreateFrame("Frame")
for _,e in ipairs({"NAME_PLATE_CREATED","NAME_PLATE_UNIT_ADDED","NAME_PLATE_UNIT_REMOVED","PLAYER_REGEN_DISABLED","PLAYER_REGEN_ENABLED"}) do listener:RegisterEvent(e) end
listener:SetScript("OnEvent",function(_,event)
    local key=({NAME_PLATE_CREATED="created",NAME_PLATE_UNIT_ADDED="added",NAME_PLATE_UNIT_REMOVED="removed",PLAYER_REGEN_DISABLED="entered",PLAYER_REGEN_ENABLED="left"})[event]
    events[key]=events[key]+1
end)
local function token(i) return "nameplate"..i end
local function guid(i) return string.format("Creature-0-0-0-0-%d-%06X",900000+i,gens[i]) end
local function ticks(n) for j=1,n do A_Admin.AdvanceTime(0.016) end end
local function count(n)
    assert(#C_NamePlate.GetNamePlates()==n,"nameplate list count mismatch")
    local seen={}
    for i,yes in pairs(active) do
        if yes then
            local root=roots[i]
            assert(C_NamePlate.GetNamePlateForUnit(token(i))==root,"incorrect binding")
            assert(root.UnitFrame and root.UnitFrame.AurasFrame,"missing native unit frame")
            assert(not seen[root.UnitFrame],"pool assigned one frame to multiple units")
            seen[root.UnitFrame]=true
        end
    end
    print("PREFLIGHT_ACTIVE "..n)
end
local function spawn(i)
    gens[i]=(gens[i] or 0)+1
    local name=string.format("PreflightPlate%02d",i)
    if not roots[i] then
        local root=CreateFrame("Frame",name,UIParent,"NamePlateScriptBaseTemplate")
        root:SetSize(150,45)
        root:SetPoint("TOPLEFT",UIParent,"TOPLEFT",40+((i-1)%8)*170,-140-math.floor((i-1)/8)*115)
        roots[i]=root
        A_Admin.FireEvent("NAME_PLATE_CREATED",root)
    end
    A_Admin.SetNameplateFixtureUnit(token(i),"Fixture "..i,guid(i),80,1,true,false,800,1000)
    A_Admin.BindNameplateFixtureFrame(token(i),name)
    roots[i]:Show()
    A_Admin.FireEvent("NAME_PLATE_UNIT_ADDED",token(i))
    assert(roots[i].UnitFrame,"NAME_PLATE_UNIT_ADDED did not acquire frame")
    active[i]=true
end
local function despawn(i)
    A_Admin.FireEvent("NAME_PLATE_UNIT_REMOVED",token(i))
    assert(roots[i].UnitFrame==nil,"NAME_PLATE_UNIT_REMOVED did not release frame")
    A_Admin.RemoveNameplateFixtureUnit(token(i))
    roots[i]:Hide()
    active[i]=false
end
local function seed(i,duration,stacks)
    A_Admin.SetNameplateFixtureAura(token(i),11,589,"Shadow Word Pain",136207,duration,stacks,false,"player","Magic",true)
end
for i=1,10 do spawn(i);seed(i,60,2) end
ticks(5);count(10)
TargetUnit(token(1));FocusUnit(token(2))
assert(UnitGUID("target")==guid(1) and UnitGUID("focus")==guid(2))
A_Admin.SetInCombat(true)
assert(InCombatLockdown() and C_Secrets.ShouldAurasBeSecret())
for i=11,20 do spawn(i);seed(i,60,3) end
ticks(5);count(20)
for i=21,40 do spawn(i);seed(i,i%2==0 and 1 or 60,3) end
ticks(5);count(40)
-- Work across many independent units while instance IDs are deliberately shared.
for cycle=1,5 do
    for i=1,20 do A_Admin.RefreshNameplateFixtureAura(token(i),11,60,2+cycle%4) end
    ticks(4)
end
ticks(80)
for i=1,10 do A_Admin.RemoveNameplateFixtureAura(token(i),11,false) end
for i=21,40 do if i%2==1 then A_Admin.RemoveNameplateFixtureAura(token(i),11,true) end end
-- End combat for public identity checks; the prior expires/removes happened in combat.
A_Admin.SetInCombat(false)
assert(not C_Secrets.ShouldAurasBeSecret())
local function aura(i) return C_UnitAuras.GetAuraDataByAuraInstanceID(token(i),11) end
for i=1,40 do
    if i>=11 and i<=20 then assert(aura(i).applications==3,"refresh mismatch")
    else assert(aura(i)==nil,"removed or expired aura survived") end
end
for i=1,20 do despawn(i) end
count(20)
assert(not UnitExists("target") and not UnitExists("focus"))
for i=1,20 do spawn(i);assert(aura(i)==nil and UnitGUID(token(i))==guid(i),"recycled stale identity") end
count(40)
TargetUnit(token(21));FocusUnit(token(40))
assert(UnitGUID("target")==guid(21) and UnitGUID("focus")==guid(40))
-- Final mixed result: each even unit has a distinct live stack, odd units empty.
A_Admin.SetInCombat(true)
for i=2,40,2 do seed(i,60,2+(i/2)%5) end
ticks(10)
assert(InCombatLockdown() and C_Secrets.ShouldAurasBeSecret())
assert(events.created==40 and events.added==60 and events.removed==20 and events.entered==2 and events.left==1,
    string.format("lifecycle events mismatch %d %d %d %d %d",events.created,events.added,events.removed,events.entered,events.left))
count(40)
print("PREFLIGHT_STRESS_COMPLETE 40 60 20")
