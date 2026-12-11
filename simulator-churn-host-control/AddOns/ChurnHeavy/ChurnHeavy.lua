local C={mode=nil,count=0,held={},started={}}
_G["ChurnHeavyControl"]=C
local function payload(dst,count,prefix)
    for i=1,count do dst[i]=prefix..":"..tostring(i)..":"..string.rep("x",1024) end
end
local f=CreateFrame("Frame",nil,UIParent)
f:RegisterEvent("PLAYER_FOCUS_CHANGED")
f:SetScript("OnEvent",function()
    if C.mode=="inner" then
        C.mode=nil
        payload(C.held,512,"ChurnHeavy-inner")
        C.innerDone=true
    end
end)
f:SetScript("OnUpdate",function()
    local mode=C.mode
    if mode=="outer" then
        C.mode=nil
        payload(C.held,256,"ChurnHeavy-before")
        A_Admin.FireEvent("PLAYER_FOCUS_CHANGED")
        assert(ChurnLightControl.innerDone,"inner callback did not execute")
        local tail={}
        payload(tail,256,"ChurnHeavy-after")
        C.tail=tail
        C.outerDone=true
    elseif mode=="release" then
        C.mode=nil
        C.held={}; C.tail=nil
    elseif mode=="table" then
        C.mode=nil
        local tmp={}
        for i=1,8192 do tmp[i]=i end
        C.count=C.count+1
    elseif mode=="overwrite" then
        C.mode=nil
        for i=1,8192 do C.held[i]=i+1 end
    elseif mode=="retain" then
        C.mode=nil
        for i=1,8192 do C.held[i]=i end
    elseif mode=="heavy" then
        local tmp={}
        payload(tmp,128,"ChurnHeavy-heavy-"..C.count)
        for i=129,4096 do tmp[i]=i end
        C.count=C.count+1
    elseif mode=="protected-error" then
        C.mode=nil
        local ok=pcall(function()
            local tmp={}
            payload(tmp,128,"ChurnHeavy-caught-error")
            error("intentional caught error")
        end)
        assert(not ok)
        payload(C.held,256,"ChurnHeavy-after-error")
    end
end)
