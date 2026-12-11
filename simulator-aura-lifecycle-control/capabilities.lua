-- Public native query controls. This does not replace any C API or seed fake plates.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
A_Admin.SetManualClock(10)
assert(not C_Secrets.ShouldAurasBeSecret())
A_Admin.AddBuff(19750,"Original",135907,30,3)
local first=C_UnitAuras.GetAuraDataByIndex("player",1,"HELPFUL")
assert(first and first.applications==3)
local id=first.auraInstanceID
A_Admin.AddBuff(19750,"Repeated",135907,45,5)
local a=C_UnitAuras.GetAuraDataByIndex("player",1,"HELPFUL")
local b=C_UnitAuras.GetAuraDataByIndex("player",2,"HELPFUL")
assert(a and b and a.auraInstanceID~=b.auraInstanceID)
print("CAP_ADD_APPENDS",a.applications,b.applications,a.auraInstanceID==id or b.auraInstanceID==id)
A_Admin.ClearBuffs()
A_Admin.AddBuff(19750,"Short",135907,1,3)
local t=C_UnitAuras.GetAuraDataByIndex("player",1,"HELPFUL").expirationTime
for i=1,80 do A_Admin.AdvanceTime(.016) end
assert(GetTime()>t)
print("CAP_RETAIL_EXPIRY_REMAINS",C_UnitAuras.GetAuraDataByIndex("player",1,"HELPFUL")~=nil)
print("CAP_NAMEPLATES",#C_NamePlate.GetNamePlates(),C_NamePlate.GetNamePlateForUnit("nameplate1")==nil,UnitExists("nameplate1"))
print("CAPABILITY_INPUT_COMPLETE")
