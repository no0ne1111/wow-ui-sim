-- Public synthetic addon: protected calls must be refused; event work timed separately.
FixtureHostSynthetic={target=0,focus=0,marker=0,own=0,forbidden=0}
local C=FixtureHostSynthetic
local f=CreateFrame("Frame")
for _,e in ipairs({"PLAYER_TARGET_CHANGED","PLAYER_FOCUS_CHANGED","RAID_TARGET_UPDATE","ADDON_ACTION_FORBIDDEN"}) do f:RegisterEvent(e) end
f:SetScript("OnEvent",function(_,event,source,verb)
    if event=="ADDON_ACTION_FORBIDDEN" then
        if source=="FixtureHostSynthetic" then C.forbidden=C.forbidden+1 end
        return
    end
    local start=debugprofilestop()
    local x=0
    for i=1,20000 do x=(x+i)%1000003 end
    C.sink=x
    if event=="PLAYER_TARGET_CHANGED" then C.target=C.target+1
    elseif event=="PLAYER_FOCUS_CHANGED" then C.focus=C.focus+1
    else C.marker=C.marker+1 end
    C.own=C.own+debugprofilestop()-start
end)
function C.BlockedTarget(u) TargetUnit(u) end
function C.BlockedFocus(u) FocusUnit(u) end
function C.BlockedMarker(u) SetRaidTarget(u,7) end
