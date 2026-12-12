-- Public synthetic fixture: no private addon source; no taint clearing.
local H=assert(A_Admin)
local query=assert(C_UnitAuras.GetAuraDataByAuraInstanceID)
assert(issecure(),"host fixture must be untainted")
H.SetInCombat(false)
H.SetManualClock(10)
H.SetNameplateFixtureUnit("nameplate1","Fixture enemy","Creature-0-0-0-0-900001-000001",80,1,true,false,800,1000)
H.SetNameplateFixtureAura("nameplate1",11,589,"Shadow Word Pain",136207,60,3,false,"player","Magic",true)
local public=assert(query("nameplate1",11))
assert(public.auraInstanceID==11)
assert(query("nameplate1",98765)==nil)
H.SetInCombat(true)
assert(InCombatLockdown() and C_Secrets.ShouldAurasBeSecret())
local plain=assert(query("nameplate1",11))
-- Use the simulator's authenticated wrapper, never unwrap or print it.
-- Prefer an actual returned wrapper if the fixture's aura is classified secret.
local protected=issecretvalue(plain.auraInstanceID) and plain.auraInstanceID or secretwrap(11)
assert(issecretvalue(protected))
local function denied()
    assert(not pcall(query,"nameplate1",11))
    assert(not pcall(query,"nameplate1",protected))
end
debug.setobjecttaint(denied,"AuraInstanceLookupControl")
denied()
assert(issecure(),"host caller taint not restored")
local ok,result=pcall(query,"nameplate1",protected)
if LOOKUP_EXPECT=="red" then
    assert(not ok and type(result)=="string" and result:find("expected number, got userdata",1,true),"expected precise conversion failure, got "..(ok and "successful call" or tostring(result)))
    print("AURA_INSTANCE_LOOKUP_RED")
else
    assert(ok and result~=nil,"protected instance lookup failed: "..(ok and "nil result" or tostring(result)))
    assert(issecretvalue(protected),"argument lost secrecy")
    if issecretvalue(plain.auraInstanceID) then assert(issecretvalue(result.auraInstanceID),"output lost secrecy") end
    assert(query("nameplate1",secretwrap(98765))==nil,"absent protected ID returned an aura")
    assert(not pcall(query,"nameplate1",secretwrap("11")),"accepted protected string as a number")
    assert(not pcall(query,"nameplate1",secretwrap(11.5)),"accepted protected fractional ID")
    print("AURA_INSTANCE_LOOKUP_GREEN")
end
H.SetInCombat(false)
assert(query("nameplate1",11).auraInstanceID==11)
print("AURA_INSTANCE_LOOKUP_COMPLETE")
