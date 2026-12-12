-- Generic stock Retail managed-aura control. No protected value is read by this fixture.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
A_Admin.SetManualClock(10)
local function ticks(n)
    for i=1,n do A_Admin.AdvanceTime(0.016) end
end
local function init(frame)
    frame:SetSize(28,28)
    local icon = frame:CreateTexture(nil, "ARTWORK")
    icon:SetAllPoints(frame)
    frame:SetIcon(icon)
    local count = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    count:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -1, 1)
    frame:SetApplicationCount(count, {})
    local duration = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    duration:SetPoint("TOP", frame, "BOTTOM", 0, -1)
    frame:SetDurationText(duration, {})
end
local function create(name, y, filter)
    local root = CreateFrame("Frame", name, UIParent)
    root:SetSize(260,50)
    root:SetPoint("CENTER", UIParent, "CENTER", 0, y)
    root:Show()
    local group = CreateFrame("ManagedAuraContainer", name.."Container", root, "CustomAuraContainerTemplate")
    group:SetPoint("TOPLEFT", root, "TOPLEFT")
    group:SetUnit("player")
    group:AddAuraGroup("control", filter, {
        maxFrameCount=3,
        initializeFrame=init,
        layout={elementWidth=28,elementHeight=28,elementSpacing=4}
    })
    group:Show()
    return root, group
end
local helpfulRoot, helpful = create("AuraExtendedHelpful", 80, "HELPFUL")
local harmfulRoot, harmful = create("AuraExtendedHarmful", -10, "HARMFUL")
ticks(3)
A_Admin.AddBuff(19750,"Refresh Control",135907,30,3)
A_Admin.AddDebuff(589,"Refresh Debuff","136207",30,4,"Magic")
ticks(10)
local id=C_UnitAuras.GetAuraDataByIndex("player",1,"HELPFUL").auraInstanceID
local debuffID=C_UnitAuras.GetAuraDataByIndex("player",1,"HARMFUL").auraInstanceID
A_Admin.SetInCombat(true)
assert(InCombatLockdown() and C_Secrets.ShouldAurasBeSecret())
A_Admin.AddBuff(17,"Unchanged Control",135940,60,2)
ticks(10)
local observed={}
local listener=CreateFrame("Frame")
listener:RegisterUnitEvent("UNIT_AURA","player")
listener:SetScript("OnEvent",function(_,event,unit,info)
    if unit=="player" and info and info.updatedAuraInstanceIDs then
        assert(issecretvalue(info)==C_Secrets.ShouldAurasBeSecret())
        assert(not info.isFullUpdate)
        assert(info.addedAuras==nil and info.removedAuraInstanceIDs==nil)
        assert(#info.updatedAuraInstanceIDs==1)
        observed[#observed+1]=info.updatedAuraInstanceIDs[1]
    end
end)
assert(not pcall(A_Admin.RefreshPlayerAura, 999999, 30, 2))
assert(not pcall(A_Admin.RefreshPlayerAura, id, -1, 2))
assert(not pcall(A_Admin.RefreshPlayerAura, id, 30, 1.5))
assert(#observed==0)
A_Admin.RefreshPlayerAura(id,45,5)
A_Admin.RefreshPlayerAura(debuffID,45,6)
ticks(10)
assert(#observed==2 and observed[1]==id and observed[2]==debuffID)
-- Verify access remains denied in restricted addon contexts without querying
-- or changing any protected values from the fixture's addon probe.
if C_Secrets.ShouldAurasBeSecret() then
    local function addon()
        assert(not pcall(C_UnitAuras.GetAuraDataByAuraInstanceID,"player",id))
        assert(debug.getstacktaint()=="RefreshProbe")
    end
    debug.setobjecttaint(addon,"RefreshProbe")
    addon()
end
print("REFRESH_INPUT_COMPLETE combat-refresh")
