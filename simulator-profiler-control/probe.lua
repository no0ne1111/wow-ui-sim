local A,B,I=ProfilerLightControl,ProfilerHeavyControl,ProfilerIdleControl
assert(A and B and I,"synthetic addons not loaded")
assert(C_AddOnProfiler.IsEnabled(),"profiler disabled")
local function metric(name,m) return C_AddOnProfiler.GetAddOnMetric(name,m) end
local function read(fn,...)
    if type(fn)~="function" then return "unsupported" end
    local ok,v=pcall(fn,...)
    if not ok then return "error" end
    return tostring(v)
end
local names={"ProfilerLight","ProfilerHeavy","ProfilerIdle"}
local function snapshot(phase)
    for i,name in ipairs(names) do
        local c=({A,B,I})[i]
        print(string.format("CAL_CPU %s %s %d %.9f %.9f %.9f %.9f %.9f",phase,name,c.count,c.sum,c.peak,metric(name,0),metric(name,1),metric(name,4)))
    end
    print("CAL_APP "..phase.." "..tostring(C_AddOnProfiler.GetApplicationMetric(0)).." "..tostring(C_AddOnProfiler.GetOverallMetric(0)).." "..tostring(C_AddOnProfiler.GetOverallMetric(4)))
end
local function memory(phase)
    if type(UpdateAddOnMemoryUsage)=="function" then pcall(UpdateAddOnMemoryUsage) end
    print("CAL_MEM "..phase.." "..read(collectgarbage,"count").." "..read(GetAddOnMemoryUsage,"ProfilerLight").." "..read(GetAddOnMemoryUsage,"ProfilerHeavy").." "..read(GetAddOnMemoryUsage,"ProfilerIdle"))
end
A_Admin.SetManualClock(10)
for i=1,30 do A_Admin.AdvanceTime(0.016) end
snapshot("baseline")
A.active=true; B.active=true; I.active=true
for i=1,120 do A_Admin.AdvanceTime(0.016) end
snapshot("steady")
B.loops=B.loops*12
A_Admin.AdvanceTime(0.016)
B.loops=B.loops/12
snapshot("spike")
A.active=false;B.active=false;I.active=false
for i=1,30 do A_Admin.AdvanceTime(0.016) end
snapshot("quiet")
assert(A.count==121 and B.count==121 and I.count==121,"unexpected OnUpdate callback count")
print("CAL_CLOCK "..read(C_AddOnProfiler.GetTicksPerSecond))
local function gc() return read(collectgarbage,"collect") end
print("CAL_GC "..gc())
memory("baseline")
B.Allocate(2048,1024)
memory("allocated")
print("CAL_GC "..gc())
memory("retained")
B.Release()
print("CAL_GC "..gc())
memory("released")
-- Separate temporary-allocation churn: retained memory is not cumulative allocations.
for i=1,5 do B.Allocate(512,1024); B.Release(); memory("churn"..i) end
print("CAL_GC "..gc())
memory("afterchurn")
print("PROFILER_CALIBRATION_COMPLETE")
