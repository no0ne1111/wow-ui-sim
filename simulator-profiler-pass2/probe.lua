local H=A_Admin
local C=assert(ProfilerPulseControl)
local P=C_AddOnProfiler
local E=Enum.AddOnProfilerMetric
local name="ProfilerPulse"
assert(E.LastTime==3 and E.CountTimeOver1Ms==5 and E.CountTimeOver5Ms==6 and E.CountTimeOver50Ms==8,"unexpected profiler enum")
local ids={E.CountTimeOver1Ms,E.CountTimeOver5Ms,E.CountTimeOver50Ms}
local thresholds={1,5,50}
local function read(metric) return P.GetAddOnMetric(name,metric) end
local function counts()
    return {read(ids[1]),read(ids[2]),read(ids[3])}
end
local function close(a,b) return math.abs(a-b)<=1e-7*math.max(1,math.abs(a),math.abs(b)) end
H.SetInCombat(false)
H.SetManualClock(10)
-- Run a startup spike, then advance ten seconds WITHOUT profiler queries.
C.target=60
for i=1,200 do H.AdvanceTime(0.05) end
assert(C.count==1 and C.body==0)
local baseline=counts()
if CPU_EXPECT_COUNTERS then
    for j=1,3 do assert(baseline[j]>=1,"startup spike counter missing") end
else
    for j=1,3 do assert(baseline[j]==0,"previous binary unexpectedly implements counters") end
end
print("CPU_PASS2 BASELINE "..table.concat(baseline," "))
-- 10ms simulation ticks; sample completed frame every 50ms.
-- Add one deliberate unsampled large spike and a smaller sampled spike.
local window={}
local expected={0,0,0}
local exactSum,exactPeak,sampleSum,samplePeak,samples=0,0,0,0,0
local rollingChecks=0
for i=1,180 do
    local target=0
    if i==12 then target=60
    elseif i==25 then target=7
    elseif i==58 or i==90 or i==150 then target=2
    elseif i%17==0 then target=0.2 end
    C.target=target
    H.AdvanceTime(0.01)
    local v=read(E.LastTime)
    assert(v>=0)
    if target>0 then
        assert(C.body>=target,"synthetic pulse did not reach requested measured duration")
        assert(v>=C.body*0.85 and v<=C.body*1.65,"callback span not close to independent timed body")
    end
    exactSum=exactSum+v;exactPeak=math.max(exactPeak,v)
    for j=1,3 do if v>thresholds[j] then expected[j]=expected[j]+1 end end
    window[#window+1]=v
    if #window>60 then table.remove(window,1) end
    if #window==60 then
        local sum=0
        for _,value in ipairs(window) do sum=sum+value end
        assert(close(read(E.RecentAverageTime),sum/60),"rolling average mismatch")
        rollingChecks=rollingChecks+1
    end
    if i%5==0 then
        local rows=P.GetTopKAddOnsForMetric(E.LastTime,100)
        local observed
        for _,row in ipairs(rows) do if row.addOnName==name then observed=row.metricValue end end
        if observed==nil then observed=read(E.LastTime) end
        assert(close(observed,v),"TopK LastTime differs from direct query")
        samples=samples+1;sampleSum=sampleSum+observed
        samplePeak=math.max(samplePeak,observed)
    end
end
local after=counts()
assert(samples==36 and rollingChecks==121)
assert(expected[1]>=5 and expected[2]>=2 and expected[3]>=1)
assert(exactPeak>=50 and samplePeak<exactPeak,"unsampled peak was not distinguished")
for j=1,3 do
    if CPU_EXPECT_COUNTERS then assert(after[j]-baseline[j]==expected[j],"threshold counter mismatch")
    else assert(after[j]-baseline[j]==0,"previous counter unexpectedly changed") end
end
print(string.format("CPU_PASS2 STATS %d %d %.9f %.9f %.9f %.9f %.9f %.9f",180,samples,exactSum/180,exactPeak,sampleSum/samples,samplePeak,read(E.RecentAverageTime),read(E.SessionAverageTime)))
print("CPU_PASS2 EXPECTED "..table.concat(expected," "))
print("CPU_PASS2 COUNTERS "..table.concat({after[1]-baseline[1],after[2]-baseline[2],after[3]-baseline[3]}," "))
print("CPU_PASS2 COMPLETE "..(CPU_EXPECT_COUNTERS and "candidate" or "previous"))
