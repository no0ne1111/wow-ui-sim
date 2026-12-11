-- Native player state and default Blizzard UI; no custom event payload or aura API override.
A_Admin.SetInCombat(false)
A_Admin.ClearBuffs()
assert(not InCombatLockdown())
assert(not C_Secrets.ShouldAurasBeSecret())
A_Admin.AddBuff(19750, "Control Buff", 135907, 120, 3)
A_Admin.AddBuff(17, "Second Control Buff", 135940, 120, 2)
C_Spell.CancelSpellByID(19750)
print("CANDIDATE_INPUT_COMPLETE public-two-incremental-remove")
