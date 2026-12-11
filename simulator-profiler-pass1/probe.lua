local H=A_Admin
local A,B=assert(MeasurementActorControl),assert(MeasurementChildControl)
local P=C_AddOnProfiler
local E=Enum.AddOnProfilerMetric
assert(E.LastTime==3)
H.SetManualClock(10)
H.SetInCombat(false)
local function ticks(n) for i=1,n do H.AdvanceTime(0.016) end end
ticks(80)
local function phase(label,mode,n,nested)
    A.count=0;A.own=0;A.inclusive=0;A.peak=0;A.mode=mode
    B.active=nested;B.count=0;B.sum=0;B.peak=0
    local actor,child,actorPeak,childPeak=0,0,0,0
    for i=1,n do
        H.AdvanceTime(0.016)
        local a=P.GetAddOnMetric("MeasurementActor",E.LastTime)
        local b=P.GetAddOnMetric("MeasurementChild",E.LastTime)
        actor=actor+a;child=child+b
        actorPeak=math.max(actorPeak,a);childPeak=math.max(childPeak,b)
        local rows=P.GetTopKAddOnsForMetric(E.LastTime,10000)
        local foundA,foundB=false,false
        for _,r in ipairs(rows) do
            if r.addOnName=="MeasurementActor" then assert(r.metricValue==a);foundA=true end
            if r.addOnName=="MeasurementChild" then assert(r.metricValue==b);foundB=true end
        end
        assert(foundA and foundB)
        assert(P.GetOverallMetric(E.LastTime)>=a+b-1e-8)
        assert(P.GetApplicationMetric(E.LastTime)>=0)
    end
    A.mode="idle";B.active=false
    assert(A.count==n and B.count==(nested and n or 0))
    local childRecent=P.GetAddOnMetric("MeasurementChild",E.RecentAverageTime)
    print(string.format("CPU_PASS1 PHASE %s %d %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f",label,n,actor,child,A.own,A.inclusive,B.sum,actorPeak,childPeak,childRecent))
    if CPU_EXPECT_CANDIDATE then
        assert(actor>0 and A.own>0)
        assert(actor>=A.own*0.85 and actor<=A.own*1.65,"actor attribution not close to independently timed body")
        assert(actorPeak>0)
        if nested then
            assert(child>0 and childPeak>0 and childRecent>0,"nested child missing")
            assert(child>=B.sum*0.85 and child<=B.sum*1.65,"child attribution not close to independently timed body")
            assert(actor+child<=A.inclusive*1.35,"nested spans double counted")
        else
            assert(child==0,"inactive child attributed work")
        end
    else
        assert(actor==0 and child==0,"fallback unexpectedly changed LastTime")
        if nested then assert(B.sum>0 and childRecent==0,"fallback unexpectedly changed native-event attribution") end
    end
end
phase("direct","arithmetic",60,false)
phase("nested","nested",60,true)
ticks(80)
local a=P.GetAddOnMetric("MeasurementActor",E.LastTime)
local b=P.GetAddOnMetric("MeasurementChild",E.LastTime)
local ar=P.GetAddOnMetric("MeasurementActor",E.RecentAverageTime)
local br=P.GetAddOnMetric("MeasurementChild",E.RecentAverageTime)
assert(b==0 and br==0)
-- The actor has a registered idle OnUpdate; tiny nonzero callback overhead is expected.
assert(a>=0 and a<0.5 and ar>=0 and ar<0.5)
print("CPU_PASS1 IDLE "..a.." "..b.." "..ar.." "..br)
print("CPU_PASS1 COMPLETE "..(CPU_EXPECT_CANDIDATE and "candidate" or "fallback"))
