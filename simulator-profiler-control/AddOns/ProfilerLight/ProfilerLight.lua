local C={count=0,sum=0,peak=0,active=false,sink=0,loops=15000}
_G["ProfilerLightControl"]=C
local frame=CreateFrame("Frame",nil,UIParent)
frame:SetScript("OnUpdate",function()
    if not C.active then return end
    local start=debugprofilestop()
    local x=C.sink
    for i=1,C.loops do x=(x+i)%1000003 end
    C.sink=x
    local elapsed=debugprofilestop()-start
    C.count=C.count+1
    C.sum=C.sum+elapsed
    C.peak=math.max(C.peak,elapsed)
end)
function C.Allocate(n,size)
    C.retained={}
    for i=1,n do C.retained[i]=tostring(i)..":"..string.rep("x",size) end
end
function C.Release() C.retained=nil end
