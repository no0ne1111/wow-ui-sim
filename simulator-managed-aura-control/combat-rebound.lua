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
A_Admin.SetInCombat(true)
assert(InCombatLockdown() and C_Secrets.ShouldAurasBeSecret())
A_Admin.AddBuff(19750, "Control Buff", 135907, 30, 3)
A_Admin.AddBuff(17, "Second Control Buff", 135940, 30, 2)
A_Admin.AddDebuff(589, "Control Debuff", "136207", 30, 4, "Magic")
ticks(10)
A_Admin.ClearBuffs()
ticks(10)
A_Admin.AddBuff(19750, "Control Buff Replacement", 135907, 30, 5)
A_Admin.AddDebuff(589, "Control Debuff Replacement", "136207", 30, 6, "Magic")
ticks(10)
print("MANAGED_AURA_INPUT_COMPLETE combat-rebound")
