-- Only documented simulator state inputs. No aura API override or native UI modification.
test("player helpful and harmful auras, stack values, removal and clear", function()
    A_Admin.SetInCombat(false)
    A_Admin.ClearBuffs()
    local seen = 0
    local frame = CreateFrame("Frame")
    frame:RegisterUnitEvent("UNIT_AURA", "player")
    frame:SetScript("OnEvent", function(_, _, unit, info)
        if unit == "player" and info and not issecretvalue(info) then
            seen = seen + 1
        end
    end)
    A_Admin.AddBuff(19750, "Control Buff", 135907, 30, 3)
    A_Admin.AddDebuff(589, "Control Debuff", "136207", 30, 1, "Magic")
    local ids = C_UnitAuras.GetUnitAuraInstanceIDs("player", "HELPFUL")
    assertEquals(1, #ids)
    local data = C_UnitAuras.GetAuraDataByAuraInstanceID("player", ids[1])
    assertEquals(19750, data.spellId)
    assertEquals(3, data.applications)
    assertEquals(135907, data.icon)
    local debuffs = C_UnitAuras.GetUnitAuraInstanceIDs("player", "HARMFUL")
    assertEquals(1, #debuffs)
    local harmful = C_UnitAuras.GetAuraDataByAuraInstanceID("player", debuffs[1])
    assertEquals(589, harmful.spellId)
    assertEquals("Magic", harmful.dispelName)
    A_Admin.RemoveBuff(19750)
    assertEquals(0, #C_UnitAuras.GetUnitAuraInstanceIDs("player", "HELPFUL"))
    assertEquals(1, #C_UnitAuras.GetUnitAuraInstanceIDs("player", "HARMFUL"))
    A_Admin.ClearBuffs()
    assertEquals(0, #C_UnitAuras.GetUnitAuraInstanceIDs("player", "HARMFUL"))
    frame:UnregisterAllEvents()
    assertTrue(seen >= 4)
end)
test("combat restriction and opaque event delivery", function()
    A_Admin.SetInCombat(false)
    A_Admin.ClearBuffs()
    local seen = 0
    local secret = 0
    local frame = CreateFrame("Frame")
    frame:RegisterUnitEvent("UNIT_AURA", "player")
    frame:SetScript("OnEvent", function(_, _, unit, info)
        if unit == "player" then
            seen = seen + 1
            if issecretvalue(info) then secret = secret + 1 end
        end
    end)
    A_Admin.SetInCombat(true)
    local locked = InCombatLockdown()
    local restricted = C_Secrets.ShouldAurasBeSecret()
    A_Admin.AddBuff(19750, "Control Buff", 135907, 30, 3)
    A_Admin.RemoveBuff(19750)
    A_Admin.SetInCombat(false)
    frame:UnregisterAllEvents()
    A_Admin.ClearBuffs()
    assertTrue(locked)
    assertTrue(restricted)
    assertTrue(seen >= 2)
    assertEquals(seen, secret)
end)
