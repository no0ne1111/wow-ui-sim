local A,B,I=MemoryLightControl,MemoryHeavyControl,MemoryIdleControl
assert(A and B and I,"synthetic memory addons not loaded")
local names={"MemoryLight","MemoryHeavy","MemoryIdle"}
local function snapshot(phase)
    collectgarbage("collect")
    UpdateAddOnMemoryUsage()
    for _,name in ipairs(names) do
        local live,new,objects,newobjects=A_Admin.GetAccountedAddOnMemory(name)
        local kb=GetAddOnMemoryUsage(name)
        assert(math.abs(kb*1024-live)<0.001,"legacy snapshot mismatch")
        print(string.format("MEM_OWNER %s %s %.0f %.0f %.0f %.0f",phase,name,live,new,objects,newobjects))
    end
end
A_Admin.SetManualClock(10)
for i=1,5 do A_Admin.AdvanceTime(0.016) end
snapshot("baseline")
B.mode="allocate"
A_Admin.AdvanceTime(0.016)
snapshot("frame")
B.mode="release"
A_Admin.AdvanceTime(0.016)
snapshot("release")
A.mode="event"
A_Admin.FireEvent("PLAYER_TARGET_CHANGED")
snapshot("event")
B.mode="timer"
A_Admin.AdvanceTime(0.016)
A_Admin.AdvanceTime(0.016)
assert(B.timerDone,"timer did not run")
snapshot("timer")
A.mode="release";B.mode="release"
A_Admin.AdvanceTime(0.016)
snapshot("released")
for i=1,5 do B.mode="churn";A_Admin.AdvanceTime(0.016) end
snapshot("churn")
assert(B.count==5)
print("MEMORY_HOST_CONTROL_COMPLETE")
