"""Headless PoB2 Lua snippets for TradeQueryGenerator and item upgrade scoring."""

LUA_GENERATE_QUERY_FN = """
function(xmlText, buildName, slotName, optionsJson)
    local dkjson = require "dkjson"
    local opts = dkjson.decode(optionsJson)
    loadBuildFromXML(xmlText, buildName)
    runCallback("OnFrame")

    local slot = build.itemsTab.slots[slotName]
    if not slot then
        local names = {}
        for k, _ in pairs(build.itemsTab.slots) do
            table.insert(names, tostring(k))
        end
        table.sort(names)
        error("Unknown PoB2 slot '" .. tostring(slotName) .. "'. Valid slots: " .. table.concat(names, ", "))
    end

    if not _pyTradeQueryGen then
        _pyTradeQueryGen = new("TradeQueryGenerator"):TradeQueryGenerator({ itemsTab = build.itemsTab })
    end
    local gen = _pyTradeQueryGen
    gen.itemsTab = build.itemsTab

    gen.tradeTypeIndex = opts.tradeTypeIndex or 2
    local capturedQuery, capturedErr
    gen.requesterCallback = function(_, queryTable, errMsg)
        capturedQuery = queryTable
        capturedErr = errMsg
    end
    gen.requesterContext = {}

    local origOpenPopup = main.OpenPopup
    local origClosePopup = main.ClosePopup
    main.OpenPopup = function() return {} end
    main.ClosePopup = function() end

    local ok, runErr = pcall(function()
        local genOpts = {
            statWeights = opts.statWeights,
            maxPrice = opts.maxPrice,
            maxPriceType = opts.maxPriceType,
            maxLevel = opts.maxLevel,
            sockets = opts.sockets,
            includeCorrupted = opts.includeCorrupted,
            includeMirrored = opts.includeMirrored,
            includeRunes = opts.includeRunes,
            jewelType = opts.jewelType or "Base",
            requiredMods = opts.requiredMods,
            blockedMods = opts.blockedMods,
        }
        gen:StartQuery(slot, genOpts)
        local guard = 0
        while gen.calcContext and gen.calcContext.co do
            guard = guard + 1
            if guard > 50000 then
                error("TradeQueryGenerator coroutine exceeded safety iteration limit")
            end
            gen:OnFrame()
        end
    end)

    main.OpenPopup = origOpenPopup
    main.ClosePopup = origClosePopup

    if not ok then
        error(runErr)
    end
    if capturedErr then
        error(capturedErr)
    end
    if not capturedQuery then
        error("TradeQueryGenerator produced no query")
    end

    local topWeights = {}
    for i = 1, math.min(#(gen.modWeights or {}), 15) do
        local mw = gen.modWeights[i]
        table.insert(topWeights, {
            tradeModId = mw.tradeModId,
            weight = mw.weight,
            meanStatDiff = mw.meanStatDiff,
        })
    end
    return dkjson.encode({ query = capturedQuery, top_weights = topWeights })
end
"""

LUA_SCORE_LISTINGS_FN = """
function(xmlText, buildName, slotName, itemStringsJson, statWeightsJson)
    local dkjson = require "dkjson"
    local itemStrings = dkjson.decode(itemStringsJson)
    local statWeights = dkjson.decode(statWeightsJson)
    if not _pyTradeQueryGen then
        _pyTradeQueryGen = new("TradeQueryGenerator"):TradeQueryGenerator({ itemsTab = build.itemsTab })
    end
    local weightedRatioFn = _pyTradeQueryGen.WeightedRatioOutputs

    loadBuildFromXML(xmlText, buildName)
    runCallback("OnFrame")

    if not build.itemsTab.slots[slotName] then
        error("Unknown PoB2 slot '" .. tostring(slotName) .. "'")
    end

    local calcFunc, baseOutput = build.calcsTab:GetMiscCalculator()
    local totalWeight = 0
    for _, sw in ipairs(statWeights) do
        totalWeight = totalWeight + (sw.weightMult or 1)
    end
    if totalWeight == 0 then totalWeight = 1 end

    local function pickMetrics(out)
        local fullDps = out.FullDPS
        if fullDps == nil then
            fullDps = (out.CombinedDPS or 0) + (out.Minion and out.Minion.CombinedDPS or 0)
        end
        return {
            FullDPS = fullDps or 0,
            CombinedDPS = out.CombinedDPS or 0,
            TotalEHP = out.TotalEHP or 0,
            Life = out.Life or 0,
            EnergyShield = out.EnergyShield or 0,
            Armour = out.Armour or 0,
            Evasion = out.Evasion or 0,
            Spirit = out.Spirit or 0,
            SpiritUnreserved = out.SpiritUnreserved or 0,
            FireResist = out.FireResist or 0,
            ColdResist = out.ColdResist or 0,
            LightningResist = out.LightningResist or 0,
            ChaosResist = out.ChaosResist or 0,
        }
    end

    local baseMetrics = pickMetrics(baseOutput)
    local scores = {}
    for _, rawStr in ipairs(itemStrings) do
        local item = new("Item"):Item(rawStr)
        if item and item.base then
            local newOut = calcFunc({ repSlotName = slotName, repItem = item })
            local ratio = weightedRatioFn(baseOutput, newOut, statWeights)
            local m = pickMetrics(newOut)
            table.insert(scores, {
                valid = true,
                score_pct = (ratio / totalWeight - 1) * 100,
                metrics = m,
            })
        else
            table.insert(scores, { valid = false, score_pct = -999999 })
        end
    end
    return dkjson.encode({ base = baseMetrics, scores = scores })
end
"""
