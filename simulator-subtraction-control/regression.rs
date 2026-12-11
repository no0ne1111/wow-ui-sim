
#[test]
fn trusted_aura_subtraction_regression() -> LuaResult<()> {
    let mut lua = host_number_inspector_lua()?;
    lua.exec(r#"
        local x = secretwrap(42)
        local y = secretwrap(10)
        local ok, a = pcall(function() return x - 2 end)
        if not ok then error("AURA_SUBTRACTION_RED " .. tostring(a)) end
        assert(issecretvalue(a) and secretunwrap(a) == 40)
        local b = 50 - x
        local c = x - y
        assert(issecretvalue(b) and secretunwrap(b) == 8)
        assert(issecretvalue(c) and secretunwrap(c) == 32)
        assert(not issecretvalue(8 - 3) and 8 - 3 == 5)
        assert(not pcall(function() return secretwrap("42") - 2 end))
        assert(not pcall(function() return x + 1 end))
        assert(not pcall(function() return x - {} end))
    "#)
}

#[test]
fn restricted_aura_subtraction_regression() -> LuaResult<()> {
    let mut lua = host_number_inspector_lua()?;
    lua.exec(r#"
        local x = HostNumber
        local function subtract() return x - 2 end
        local function addon()
            assert(not pcall(subtract))
            assert(not pcall(function() return 50 - x end))
            assert(not pcall(function() return x - x end))
            assert(debug.getstacktaint() == 'AuraSubtractionProbe')
        end
        debug.setobjecttaint(addon, 'AuraSubtractionProbe')
        addon()
        local function revoked()
            drop_number_access()
            assert(not pcall(subtract))
            assert(not pcall(function() return 50 - x end))
            securecall(function()
                assert(not pcall(subtract))
            end)
        end
        revoked()
        assert(issecure())
        assert(issecretvalue(x) and secretunwrap(x) == 42)
    "#)
}
