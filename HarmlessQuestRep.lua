-- Harmless Quest Rep Rewards, by HarmlessHarm. Credits are in README.md.
local addonName, ns = ...

local frame = CreateFrame("Frame")
frame:RegisterEvent("ADDON_LOADED")
frame:RegisterEvent("QUEST_DETAIL") -- a quest giver offers a quest
frame:RegisterEvent("QUEST_COMPLETE") -- you can hand a quest in

local function PrintRewards()
    local rewards = ns.GetRewards(GetQuestID())
    if not rewards then return end
    print("Rep Reward:")
    for _, reward in ipairs(rewards) do
        print(reward.name .. ": " .. ns.FormatAmount(reward.amount))
    end
end

frame:SetScript("OnEvent", function(self, event, name)
    if event ~= "ADDON_LOADED" then
        PrintRewards()
    elseif name == addonName then
        self:UnregisterEvent("ADDON_LOADED")
        QRepDB = QRepDB or {}
        if QRepDB.FACTION_LENGTH == nil then QRepDB.FACTION_LENGTH = 3 end
        if QRepDB.SHOW_TOOLTIP == nil then QRepDB.SHOW_TOOLTIP = true end
        ns.HookQuestLog()
        ns.HookTooltips()
    end
end)

local function ShowHelp()
    print("Harmless Quest Rep Rewards")
    print("- /qr tooltip turns reputation in tooltips on or off")
    print("- /qr taglength 5 shows 5 letters of the faction name in tags")
    print("- /qr taglength 0 shows the whole faction name")
end

SLASH_QREP1 = "/qr"
SLASH_QREP2 = "/qrep"
SLASH_QREP3 = "/questrep"
SlashCmdList["QREP"] = function(input)
    local command, value = input:lower():match("^%s*(%S*)%s*(%S*)")
    if command == "tooltip" or command == "tt" then
        QRepDB.SHOW_TOOLTIP = not QRepDB.SHOW_TOOLTIP
        print("Reputation in tooltips is now " .. (QRepDB.SHOW_TOOLTIP and "on" or "off"))
    elseif command == "taglength" or command == "tl" then
        local length = tonumber(value)
        if length then
            QRepDB.FACTION_LENGTH = math.max(0, math.floor(length))
            if ns.RefreshQuestLog then ns.RefreshQuestLog() end
        else
            print("Give a number, for example /qr taglength 5")
        end
    else
        ShowHelp()
    end
end
