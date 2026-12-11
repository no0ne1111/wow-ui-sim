-- Public synthetic callback. No private addon code.
local C={target=0,body=0,count=0}
ProfilerPulseControl=C
local f=CreateFrame("Frame",nil,UIParent)
f:SetScript("OnUpdate",function()
    local target=C.target
    if target<=0 then C.body=0;return end
    C.target=0
    local start=debugprofilestop()
    local x=C.sink or 0
    local elapsed=0
    for batch=1,20000 do
        for i=1,1000 do x=(x+i)%1000003 end
        elapsed=debugprofilestop()-start
        if elapsed>=target then break end
    end
    C.sink=x
    C.body=debugprofilestop()-start
    C.count=C.count+1
end)
