local A,B,I=ProfilerLightControl,ProfilerHeavyControl,ProfilerIdleControl
assert(A and B and I)
A_Admin.SetManualClock(10)
for i=1,30 do A_Admin.AdvanceTime(0.016) end
A.active=true;B.active=true;I.active=true
-- Pure callback arithmetic plus allocations inside the actual owner callback.
local start=debugprofilestop()
for i=1,240 do A_Admin.AdvanceTime(0.016) end
local elapsed=debugprofilestop()-start
assert(A.count==240 and B.count==240 and I.count==240)
print(string.format("PREFLIGHT_OVERHEAD %.9f %.9f %.9f %.9f %.9f %.9f",elapsed,A.sum,B.sum,C_AddOnProfiler.GetAddOnMetric("ProfilerLight",1),C_AddOnProfiler.GetAddOnMetric("ProfilerHeavy",1),C_AddOnProfiler.GetAddOnMetric("ProfilerHeavy",4)))
print("PREFLIGHT_OVERHEAD_COMPLETE")
