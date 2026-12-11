local B=ChurnHeavyControl
assert(B)
A_Admin.SetManualClock(10)
for i=1,10 do A_Admin.AdvanceTime(0.016) end
B.mode="heavy"
local start=debugprofilestop()
for i=1,120 do A_Admin.AdvanceTime(0.016) end
local elapsed=debugprofilestop()-start
B.mode=nil
assert(B.count==120)
print(string.format("CHURN_HEAVY %.9f %.9f %.9f",elapsed,C_AddOnProfiler.GetAddOnMetric("ChurnHeavy",1),C_AddOnProfiler.GetAddOnMetric("ChurnHeavy",4)))
print("CHURN_HEAVY_COMPLETE")
