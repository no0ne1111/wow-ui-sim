-- Host fixture only: never replace game API functions, modify the UI code, or inspect secret values.
local kind, context, mode = CONTROL_KIND, CONTROL_CONTEXT, CONTROL_MODE
local combat = context=="combat"
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
A_Admin.SetManualClock(10)
local function ticks(n) for i=1,n do A_Admin.AdvanceTime(0.016) end end
local function spawn(token,guid,name)
    A_Admin.SetNameplateFixtureUnit(token,name,guid,80,1,true,false,800,1000)
end
local g1,g2,g3="Creature-0-0-0-0-900001-000001","Creature-0-0-0-0-900002-000002","Creature-0-0-0-0-900003-000003"
spawn("nameplate1",g1,"Fixture One")
spawn("nameplate2",g2,"Fixture Two")
local groups={}
local roots={}
local function init(frame)
    frame:SetSize(28,28)
    local icon=frame:CreateTexture(nil,"ARTWORK")
    icon:SetAllPoints(frame)
    frame:SetIcon(icon)
    local count=frame:CreateFontString(nil,"OVERLAY","GameFontNormalSmall")
    count:SetPoint("BOTTOMRIGHT",frame,"BOTTOMRIGHT",-1,1)
    frame:SetApplicationCount(count,{})
    local duration=frame:CreateFontString(nil,"OVERLAY","GameFontNormalSmall")
    duration:SetPoint("TOP",frame,"BOTTOM",0,-1)
    frame:SetDurationText(duration,{})
end
local function managed(name,x,y,token,filter)
    local root=CreateFrame("Frame",name,UIParent)
    root:SetSize(160,50)
    root:SetPoint("CENTER",UIParent,"CENTER",x,y)
    root:Show()
    local group=CreateFrame("ManagedAuraContainer",name.."Container",root,"CustomAuraContainerTemplate")
    group:SetPoint("TOPLEFT",root,"TOPLEFT")
    group:SetUnit(token)
    group:AddAuraGroup("control",filter,{maxFrameCount=3,initializeFrame=init,layout={elementWidth=28,elementHeight=28,elementSpacing=4}})
    group:Show()
    return root,group
end
local function stock(name,x,token)
    local root=CreateFrame("Frame",name,UIParent,"NamePlateScriptBaseTemplate")
    root:SetSize(180,45)
    root:SetPoint("CENTER",UIParent,"CENTER",x,0)
    root:Show()
    -- This is Blizzard's actual driver, using its documented script-base template.
    -- The host calls lifecycle entry points; native world NAME_PLATE events are
    -- NOT claimed as tested.
    NamePlateDriverFrame:OnNamePlateCreated(root)
    A_Admin.BindNameplateFixtureFrame(token,name)
    NamePlateDriverFrame:OnNamePlateAdded(token)
    assert(root.UnitFrame and root.UnitFrame.AurasFrame,"stock plate initialization failed")
    assert(root.UnitFrame.AurasFrame.DebuffListFrame:IsShown(),"stock debuff list hidden")
    return root
end
if kind=="stock" then
    assert(NamePlateDriverFrame and NamePlateDriverFrame.OnNamePlateCreated,"stock nameplate driver unavailable")
    C_CVar.SetCVarBitfield(NamePlateConstants.ENEMY_NPC_AURA_DISPLAY_CVAR,Enum.NamePlateEnemyNpcAuraDisplay.Debuffs,true)
    C_CVar.SetCVar(NamePlateConstants.SHOW_ALL_PERSONAL_AURAS_CVAR,"1")
    C_CVar.SetCVar(NamePlateConstants.SIMPLIFIED_TYPES_CVAR,"0")
    assert(CVarCallbackRegistry:GetCVarValueBool(NamePlateConstants.SHOW_ALL_PERSONAL_AURAS_CVAR),"personal aura CVar not applied")
    roots[1]=stock("NativePlateOne",-180,"nameplate1")
    roots[2]=stock("NativePlateTwo",180,"nameplate2")
else
    roots[1],groups[1]=managed("ManagedPlateOneHarmful",-180,0,"nameplate1","HARMFUL")
    roots[2],groups[2]=managed("ManagedPlateTwoHarmful",180,0,"nameplate2","HARMFUL")
    roots[3],groups[3]=managed("ManagedPlateOneHelpful",-180,80,"nameplate1","HELPFUL")
    roots[4],groups[4]=managed("ManagedPlateTwoHelpful",180,80,"nameplate2","HELPFUL")
    A_Admin.BindNameplateFixtureFrame("nameplate1","ManagedPlateOneHarmful")
    A_Admin.BindNameplateFixtureFrame("nameplate2","ManagedPlateTwoHarmful")
end
TargetUnit("nameplate1")
FocusUnit("nameplate2")
ticks(3)
print("NAMEPLATE_SETUP_COMPLETE "..kind.." "..context.." "..mode)
A_Admin.SetInCombat(combat)
assert(InCombatLockdown()==combat and C_Secrets.ShouldAurasBeSecret()==combat)
-- Two distinct units deliberately share an instance ID and spell.
A_Admin.SetNameplateFixtureAura("nameplate1",11,589,"Shadow Word Pain",136207,6,3,false,"player","Magic",true)
A_Admin.SetNameplateFixtureAura("nameplate2",11,589,"Shadow Word Pain",136207,60,2,false,"player","Magic",false)
if kind=="managed" then
    A_Admin.SetNameplateFixtureAura("nameplate1",12,19750,"Flash Heal",135907,60,7,true,"player",nil,true)
    A_Admin.SetNameplateFixtureAura("nameplate2",12,17,"Power Word Shield",135940,60,8,true,"player",nil,false)
end
ticks(10)
print("NAMEPLATE_SEEDED "..kind.." "..context.." "..mode)
if mode=="refresh" then
    A_Admin.RefreshNameplateFixtureAura("nameplate1",11,45,5)
elseif mode=="expire" then
    ticks(420)
elseif mode=="remove" then
    A_Admin.RemoveNameplateFixtureAura("nameplate1",11,false)
elseif mode=="recycle" then
    if kind=="stock" then
        NamePlateDriverFrame:OnNamePlateRemoved("nameplate1")
        assert(roots[1].UnitFrame==nil,"native pool release failed")
    else
        -- Rebind through a valid, empty unit token instead of passing nil.
        -- This is a token switch followed by recycling the original unit.
        groups[1]:SetUnit("player")
        groups[3]:SetUnit("player")
        ticks(3)
        print("MANAGED_RECYCLE_DETACHED "..context)
    end
    A_Admin.RemoveNameplateFixtureUnit("nameplate1")
    spawn("nameplate1",g3,"Fixture Recycled")
    A_Admin.BindNameplateFixtureFrame("nameplate1",kind=="stock" and "NativePlateOne" or "ManagedPlateOneHarmful")
    if kind=="stock" then
        NamePlateDriverFrame:OnNamePlateAdded("nameplate1")
    else
        groups[1]:SetUnit("nameplate1")
        groups[3]:SetUnit("nameplate1")
    end
    A_Admin.SetNameplateFixtureAura("nameplate1",11,589,"Shadow Word Pain",136207,45,6,false,"player","Magic",true)
elseif mode~="seed" then
    error("unknown phase")
end
ticks(10)
-- No secret aura values are read here. The host checks visible UI tree contents.
if combat then
    local function addon()
        assert(not pcall(C_UnitAuras.GetAuraDataByAuraInstanceID,"nameplate2",11))
        assert(debug.getstacktaint()=="NameplateProbe")
    end
    debug.setobjecttaint(addon,"NameplateProbe")
    addon()
end
assert(InCombatLockdown()==combat and C_Secrets.ShouldAurasBeSecret()==combat)
print("NAMEPLATE_RENDER_INPUT_COMPLETE "..kind.." "..context.." "..mode)
