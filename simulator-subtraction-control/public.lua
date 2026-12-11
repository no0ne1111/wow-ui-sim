-- The documented public admin input, without any custom aura fixture.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
assert(not InCombatLockdown())
assert(not C_Secrets.ShouldAurasBeSecret())
A_Admin.AddBuff(19750, "Control Buff", 135907, 30, 3)
print("STOCK_SUBTRACTION_INPUT_COMPLETE public")
