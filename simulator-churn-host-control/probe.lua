local A,B,I=ChurnLightControl,ChurnHeavyControl,ChurnIdleControl
assert(A and B and I)
A_Admin.SetManualClock(10)
for i=1,10 do A_Admin.AdvanceTime(0.016) end
local function snapshot(phase)
    collectgarbage("collect")
    UpdateAddOnMemoryUsage()
    for _,n in ipairs({"ChurnLight","ChurnHeavy","ChurnIdle"}) do
        local l,b,o,c,t=A_Admin.GetAccountedAddOnMemory(n)
        assert(type(t)=="number")
        assert(math.abs(GetAddOnMemoryUsage(n)*1024-l)<0.001)
        print(string.format("CHURN_OWNER %s %s %.0f %.0f %.0f %.0f %.0f",phase,n,l,b,o,c,t))
    end
end
snapshot("base")
A.mode="inner"; B.mode="outer"
A_Admin.AdvanceTime(0.016)
assert(B.outerDone and A.innerDone)
snapshot("nested")
A.mode="release";B.mode="release"; A_Admin.AdvanceTime(0.016)
snapshot("released")
B.mode="protected-error"; A_Admin.AdvanceTime(0.016)
snapshot("caught")
B.mode="release"; A_Admin.AdvanceTime(0.016)
snapshot("cleared")
B.mode="retain"; A_Admin.AdvanceTime(0.016)
snapshot("retain")
B.mode="overwrite"; A_Admin.AdvanceTime(0.016)
snapshot("overwrite")
B.mode="release"; A_Admin.AdvanceTime(0.016)
snapshot("empty")
for i=1,5 do B.mode="table"; A_Admin.AdvanceTime(0.016) end
snapshot("tables")
assert(B.count==5)
print("CHURN_HOST_COMPLETE")
