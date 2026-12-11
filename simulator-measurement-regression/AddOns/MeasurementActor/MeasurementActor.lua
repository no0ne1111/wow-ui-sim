-- Original synthetic control, independent of all private addons.
local C={mode="idle",count=0,own=0,inclusive=0,peak=0,pool={},auras=0}
MeasurementActorControl=C
local f=CreateFrame("Frame",nil,UIParent)
f:RegisterUnitEvent("UNIT_AURA","player")
f:SetScript("OnEvent",function() C.auras=C.auras+1 end)
local function makePool()
    for i=1,40 do
        local p=CreateFrame("Frame",nil,UIParent)
        p:SetSize(148,20)
        p:SetPoint("TOPLEFT",UIParent,"TOPLEFT",((i-1)%8)*150,-100-math.floor((i-1)/8)*60)
        local entry={frame=p,icons={}}
        for j=1,6 do
            local t=p:CreateTexture(nil,"ARTWORK")
            t:SetSize(20,20)
            t:SetPoint("LEFT",p,"LEFT",j*20,0)
            t:SetColorTexture(0.3,0.5,0.7,1)
            entry.icons[j]=t
        end
        p:Hide(); C.pool[i]=entry
    end
end
f:SetScript("OnUpdate",function()
    local mode=C.mode
    if mode=="idle" then return end
    local start=debugprofilestop()
    local direct=0
    if mode=="arithmetic" or mode=="nested" then
        local x=C.sink or 0
        for i=1,20000 do x=(x+i)%1000003 end
        C.sink=x
        direct=debugprofilestop()-start
        if mode=="nested" then A_Admin.FireEvent("PLAYER_FOCUS_CHANGED") end
    elseif mode=="create" then
        assert(#C.pool==0);makePool();C.mode="idle"
    elseif mode=="pool" then
        for i,p in ipairs(C.pool) do
            p.frame:SetShown((i+C.count)%2==0)
            for _,t in ipairs(p.icons) do t:SetAlpha((C.count%10+1)/10) end
        end
    elseif mode=="churn" then
        local tmp={}
        for i=1,128 do tmp[i]=tostring(C.count)..":"..tostring(i)..":"..string.rep("x",1024) end
        for i=129,4096 do tmp[i]=i end
    elseif mode=="auras" then
        A_Admin.AddBuff(900123,"Synthetic Control",136207,60,1)
        A_Admin.RemoveBuff(900123)
    elseif mode=="cleanup" then
        for _,p in ipairs(C.pool) do p.frame:Hide() end
        C.mode="idle"
    end
    local elapsed=debugprofilestop()-start
    if mode~="arithmetic" and mode~="nested" then direct=elapsed end
    C.count=C.count+1;C.own=C.own+direct
    C.inclusive=C.inclusive+elapsed;C.peak=math.max(C.peak,elapsed)
end)
