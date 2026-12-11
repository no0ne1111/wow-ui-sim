local A,B=assert(MeasurementActorControl),assert(MeasurementChildControl)
local H=A_Admin
H.SetInCombat(false)
H.ClearBuffs()
H.SetManualClock(10)
local names={"MeasurementActor","MeasurementChild"}
local E=Enum.AddOnProfilerMetric
print("MEASURE ENUM LastTime "..tostring(E and E.LastTime).." RecentAverageTime "..tostring(E and E.RecentAverageTime))
local function metric(n,m)
    if type(m)~="number" then return -1 end
    return C_AddOnProfiler.GetAddOnMetric(n,m)
end
local function snap(phase)
    collectgarbage("collect")
    UpdateAddOnMemoryUsage()
    print("MEASURE GC "..phase.." "..tostring(collectgarbage("count")))
    for _,n in ipairs(names) do
        print(string.format("MEASURE MEM %s %s %.9f",phase,n,GetAddOnMemoryUsage(n)))
        if MEASURE_MEMORY==1 and H.GetAccountedAddOnMemory then
            local l,b,o,c,t=H.GetAccountedAddOnMemory(n)
            print("MEASURE LEDGER "..phase.." "..n.." "..tostring(l).." "..tostring(b).." "..tostring(o).." "..tostring(c).." "..tostring(t))
            if H.GetAccountedAddOnMemoryBreakdown then
                local r,backed,vacant,rest,shared=H.GetAccountedAddOnMemoryBreakdown(n)
                assert(r==l and backed+rest==r and vacant<=backed)
                print(string.format("MEASURE PARTITION %s %s %.0f %.0f %.0f %.0f %.0f",phase,n,r,backed,vacant,rest,shared))
            end
        end
    end
end
local function ticks(n) for i=1,n do H.AdvanceTime(0.016) end end
ticks(60);snap("idle")
local function phase(label,mode,n,expected,nested)
    A.count=0;A.own=0;A.inclusive=0;A.peak=0;A.mode=mode
    B.count=0;B.sum=0;B.peak=0;B.active=nested or false
    local sums,peaks={0,0},{0,0}
    local maxCombined=0
    local lastId=E and E.LastTime
    local start=debugprofilestop()
    for i=1,n do
        H.AdvanceTime(0.016)
        local a,b=metric(names[1],lastId),metric(names[2],lastId)
        sums[1]=sums[1]+a;sums[2]=sums[2]+b
        peaks[1]=math.max(peaks[1],a);peaks[2]=math.max(peaks[2],b)
        maxCombined=math.max(maxCombined,a+b)
    end
    local elapsed=debugprofilestop()-start
    A.mode="idle";B.active=false
    assert(A.count==expected,"actor callback count "..label)
    assert(B.count==(nested and n or 0),"child callback count "..label)
    print(string.format("MEASURE PHASE %s %d %.9f %.9f %.9f %.9f %.9f %.9f %.9f",label,n,elapsed,A.own,A.inclusive,A.peak,B.sum,B.peak,maxCombined))
    for i,name in ipairs(names) do
        print(string.format("MEASURE CPU %s %s %.9f %.9f %.9f %.9f %.9f",label,name,metric(name,0),metric(name,1),metric(name,4),sums[i]/n,peaks[i]))
    end
    snap(label)
end
phase("arithmetic","arithmetic",60,60)
phase("nested","nested",60,60,true)
phase("create","create",60,1)
assert(#A.pool==40)
for i=1,3 do
    phase("pool"..i,"pool",60,60)
    phase("churn"..i,"churn",60,60)
    phase("cleanup"..i,"cleanup",60,1)
end
phase("auras","auras",60,60)
assert(A.auras>=120,"missing player aura callbacks")
snap("final")
print("MEASURE COMPLETE")
