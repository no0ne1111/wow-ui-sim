-- Independent endpoint contract probe, executed outside combat with fixture values.
-- No protected aura data is extracted; the selector is supplied by the test.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
A_Admin.SetDeadlyDebuffInfo(900001, "Fixture warning", 7, 2500, 3, 42, true)
A_Admin.SetDeadlyDebuffInfo(900003, "Hidden warning", 1, 1000, 1, 42, false)
local present = secretwrap(900001)
local missing = secretwrap(900002)
local suppressed = secretwrap(900003)
local fractional = secretwrap(900001.5)
local stringSecret = secretwrap("900001")
local boolSecret = secretwrap(true)
local function publicCheck()
    local row = C_Spell.GetDeadlyDebuffInfo(900001)
    assert(row.warningText == "Fixture warning" and row.priority == 7)
    assert(row.criticalTimeRemainingMs == 2500 and row.criticalStacks == 3 and row.soundKitID == 42)
    assert(select("#", C_Spell.GetDeadlyDebuffInfo(900002)) == 0)
    assert(select("#", C_Spell.GetDeadlyDebuffInfo(900003)) == 0)
end
publicCheck()
local function check()
    local before = debug.getstacktaint()
    local ok,row = pcall(C_Spell.GetDeadlyDebuffInfo,present)
    if not ok then
        print("DEADLY_SELECTOR_REJECTED",tostring(row))
        return false
    end
    assert(row.warningText == "Fixture warning" and row.priority == 7)
    assert(row.criticalTimeRemainingMs == 2500 and row.criticalStacks == 3 and row.soundKitID == 42)
    assert(select("#", C_Spell.GetDeadlyDebuffInfo(missing)) == 0)
    assert(select("#", C_Spell.GetDeadlyDebuffInfo(suppressed)) == 0)
    for _,v in ipairs({fractional,stringSecret,boolSecret}) do
        assert(not pcall(C_Spell.GetDeadlyDebuffInfo,v))
        assert(issecretvalue(v))
    end
    assert(issecretvalue(present))
    assert(debug.getstacktaint()==before)
    return true
end
local trusted=check()
local function addon()
    assert(debug.getstacktaint()=="DeadlySelectorProbe")
    local pass=check()
    assert(not pcall(secretunwrap,present))
    assert(not pcall(function() return present + 1 end))
    return pass
end
debug.setobjecttaint(addon,"DeadlySelectorProbe")
local tainted=addon()
print("DEADLY_SELECTOR_VERDICT",trusted,tainted)
