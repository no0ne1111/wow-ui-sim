local H=A_Admin
local A=assert(MeasurementActorControl)
local name="MeasurementActor"
local breakdown=H.GetAccountedAddOnMemoryBreakdown
assert((type(breakdown)=="function")==MEM_EXPECT_BREAKDOWN)
H.SetInCombat(false)
H.SetManualClock(10)
local function ticks(n) for i=1,n do H.AdvanceTime(0.016) end end
local function snap(phase)
    collectgarbage("collect")
    UpdateAddOnMemoryUsage()
    local raw,new,objects,newobjects,churn=H.GetAccountedAddOnMemory(name)
    local kb=GetAddOnMemoryUsage(name)
    assert(math.abs(kb*1024-raw)<0.001)
    local t,v,o,s=0,0,raw,0
    if MEM_EXPECT_BREAKDOWN then
        local r
        r,t,v,o,s=breakdown(name)
        assert(r==raw and t+o==raw and v>=0 and v<=t and t<=raw and s>0)
        local found=false
        for i=1,C_AddOns.GetNumAddOns() do
            local addon=C_AddOns.GetAddOnInfo(i)
            if addon==name then
                assert(math.abs(GetAddOnMemoryUsage(i)-kb)<1e-8)
                found=true
                break
            end
        end
        assert(found)
    end
    print(string.format("MEM_PASS3 SNAP %s %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.0f",phase,raw,t,v,o,s,new,churn,objects))
    return {raw=raw,t=t,v=v,new=new,churn=churn}
end
ticks(60)
local base=snap("idle")
local cached=GetAddOnMemoryUsage(name)
A.mode="create";ticks(1);assert(#A.pool==40)
collectgarbage("collect")
assert(GetAddOnMemoryUsage(name)==cached,"cache changed without explicit refresh")
local created=snap("created")
assert(created.raw>base.raw)
if MEM_EXPECT_BREAKDOWN then
    assert(created.t>base.t and created.v>base.v,"frame reservation not measured")
end
for cycle=1,3 do
    A.mode="pool";ticks(60)
    A.mode="churn";ticks(60)
    A.mode="cleanup";ticks(1)
    local row=snap("cleanup"..cycle)
    assert(math.abs(row.raw-created.raw)<65536,"retained memory increased unexpectedly")
    assert(row.new>created.new and row.churn>created.churn)
    if MEM_EXPECT_BREAKDOWN then
        assert(row.t==created.t and row.v==created.v,"backing storage changed during recycling")
    end
end
print("MEM_PASS3 COMPLETE "..(MEM_EXPECT_BREAKDOWN and "candidate" or "previous"))
