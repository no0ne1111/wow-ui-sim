local C={count=0,sum=0,peak=0,active=false}
MeasurementChildControl=C
local f=CreateFrame("Frame")
f:RegisterEvent("PLAYER_FOCUS_CHANGED")
f:SetScript("OnEvent",function()
    if not C.active then return end
    local start=debugprofilestop()
    local x=C.sink or 0
    for i=1,20000 do x=(x+i)%1000003 end
    C.sink=x
    local ms=debugprofilestop()-start
    C.count=C.count+1;C.sum=C.sum+ms;C.peak=math.max(C.peak,ms)
end)
