
#[test]
fn trusted_aura_duration_pipeline_regression() -> LuaResult<()> {
    let mut lua = host_number_inspector_lua()?;
    lua.exec(r#"
        local expires = secretwrap(120.5)
        local remaining = expires - 20
        local ok, scaled = pcall(function() return remaining / 2 end)
        if not ok then error("AURA_DURATION_RED " .. tostring(scaled)) end
        assert(issecretvalue(scaled) and secretunwrap(scaled) == 50.25)
        local clamped = math.max(scaled, 0)
        assert(issecretvalue(clamped) and secretunwrap(clamped) == 50.25)
        local minutes = math.ceil(clamped / 60)
        assert(issecretvalue(minutes) and secretunwrap(minutes) == 1)
        local zero = math.max(secretwrap(-1), 0)
        assert(issecretvalue(zero) and secretunwrap(zero) == 0)
        local reversed = 120 / secretwrap(2)
        assert(issecretvalue(reversed) and secretunwrap(reversed) == 60)
        local both = secretwrap(120) / secretwrap(2)
        assert(issecretvalue(both) and secretunwrap(both) == 60)
        assert(not issecretvalue(8 / 2) and 8 / 2 == 4)
        assert(not issecretvalue(math.max(2, 4)) and math.max(2, 4) == 4)
        assert(not issecretvalue(math.ceil(3.2)) and math.ceil(3.2) == 4)
        assert(not pcall(function() return secretwrap("42") / 2 end))
        assert(not pcall(function() return math.max(secretwrap("42"), 2) end))
        assert(not pcall(function() return math.ceil(secretwrap("42")) end))
        assert(not pcall(function() return expires + 1 end))
        assert(not pcall(function() return math.floor(expires) end))
    "#)
}

#[test]
fn restricted_aura_duration_pipeline_regression() -> LuaResult<()> {
    let mut lua = host_number_inspector_lua()?;
    lua.exec(r#"
        local x = HostNumber
        local cases = {
            function() return x / 2 end,
            function() return 100 / x end,
            function() return x / x end,
            function() return math.max(x, 100) end,
            function() return math.max(100, x) end,
            function() return math.ceil(x) end,
        }
        local function check()
            for _, f in ipairs(cases) do assert(not pcall(f)) end
        end
        local function addon()
            check()
            assert(debug.getstacktaint() == 'AuraDurationProbe')
        end
        debug.setobjecttaint(addon, 'AuraDurationProbe')
        addon()
        local function revoked()
            drop_number_access()
            check()
            securecall(check)
        end
        revoked()
        assert(issecure())
        assert(issecretvalue(x) and secretunwrap(x) == 42)
    "#)
}
