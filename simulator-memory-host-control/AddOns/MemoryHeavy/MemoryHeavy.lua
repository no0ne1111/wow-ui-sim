local C={count=0,mode=nil,held={},started={}}
_G["MemoryHeavyControl"]=C
local function payload(dst,count,size,prefix)
    for i=1,count do dst[i]=prefix..":"..tostring(i)..":"..string.rep("x",size) end
end
payload(C.started,320,1024,"MemoryHeavy-startup")
local frame=CreateFrame("Frame",nil,UIParent)
frame:RegisterEvent("PLAYER_TARGET_CHANGED")
frame:SetScript("OnEvent",function()
    if C.mode=="event" then
        payload(C.held,512,1024,"MemoryHeavy-event")
        C.mode=nil
    elseif C.mode=="nested" then
        C.mode=nil
        -- A nested host event executes the other addon's frame handler.
        A_Admin.FireEvent("PLAYER_TARGET_CHANGED")
        payload(C.held,256,1024,"MemoryHeavy-nested-after")
    end
end)
frame:SetScript("OnUpdate",function()
    if C.mode=="allocate" then
        C.mode=nil
        payload(C.held,2048,1024,"MemoryHeavy-frame")
    elseif C.mode=="timer" then
        C.mode=nil
        C_Timer.After(0.01,function()
            payload(C.held,512,1024,"MemoryHeavy-timer")
            C.timerDone=true
        end)
    elseif C.mode=="release" then
        C.mode=nil
        C.held={}
    elseif C.mode=="churn" then
        C.mode=nil
        local tmp={}
        payload(tmp,512,1024,"MemoryHeavy-churn-"..C.count)
        C.count=C.count+1
    end
end)
