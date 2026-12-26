-- Adds reputation to quest tooltips: the quest log, quest links in chat, and Questie.
local _, ns = ...

local function AddRewards(tooltip, questID)
    if not QRepDB.SHOW_TOOLTIP then return end
    local rewards = ns.GetRewards(questID)
    if not rewards then return end

    tooltip:AddLine(" ")
    tooltip:AddLine("Reputation:", 1, 1, 1)
    for _, reward in ipairs(rewards) do
        tooltip:AddDoubleLine(reward.name, ns.FormatAmount(reward.amount), 1, 1, 1, 1, 1, 1)
    end
    return true
end

local function HookQuestie()
    if not QuestieLoader then return end

    -- Questie draws its own tooltip for quest links, and shows it after this function.
    local QuestieLink = QuestieLoader:ImportModule("QuestieLink")
    if QuestieLink.CreateQuestTooltip then
        hooksecurefunc(QuestieLink, "CreateQuestTooltip", function(_, link, tooltip)
            local questID = tonumber(link:match("questie:(%d+)"))
            if questID and Questie.started and tooltip then
                AddRewards(tooltip, questID)
            end
        end)
    end

    -- Adds the tag, in white, to the quest names in Questie's tooltips and in its tracker.
    local function WithTag(name, questID)
        local tag = QRepDB.SHOW_TOOLTIP and ns.GetTag(questID)
        return tag and name .. " |cFFFFFFFF[" .. tag .. "]|r" or name
    end

    local QuestieLib = QuestieLoader:ImportModule("QuestieLib")
    local LibName = QuestieLib.GetColoredQuestName
    if LibName then
        function QuestieLib:GetColoredQuestName(questID, ...)
            return WithTag(LibName(self, questID, ...), questID)
        end
    end

    local TrackerData = QuestieLoader:ImportModule("TrackerData")
    local TrackerName = TrackerData.GetColoredQuestName
    if TrackerName then
        function TrackerData.GetColoredQuestName(quest, ...)
            return WithTag(TrackerName(quest, ...), quest.Id)
        end
    end
end

local function HookForever()
    EventRegistry:RegisterCallback("QuestMapLogTitleButton.OnEnter", function(_, _, questID)
        if AddRewards(GameTooltip, questID) then
            GameTooltip:Show() -- Makes the tooltip fit the new lines.
        end
    end, ns)

    TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Quest, function(tooltip, data)
        -- In dungeons and raids the game can hide values from addons.
        if data.id and not issecretvalue(data.id) then
            AddRewards(tooltip, data.id)
        end
    end)
end

local function HookClassic()
    hooksecurefunc("QuestLogTitleButton_OnEnter", function(button)
        local title, questID = ns.GetQuestOnButton(button)
        if not questID or not QRepDB.SHOW_TOOLTIP or not ns.GetRewards(questID) then return end
        -- The game only has a tooltip here when you're in a group.
        if not (GameTooltip:IsShown() and GameTooltip:IsOwned(button)) then
            GameTooltip_SetDefaultAnchor(GameTooltip, button)
            GameTooltip:SetText(title)
        end
        AddRewards(GameTooltip, questID)
        GameTooltip:Show()
    end)

    hooksecurefunc(ItemRefTooltip, "SetHyperlink", function(tooltip, link)
        -- Questie draws its own tooltip for these links. HookQuestie takes care of that one.
        if Questie and Questie.started then return end
        local questID = tonumber(link:match("^quest:(%d+)"))
        -- Clicking the same link again closes the tooltip.
        if questID and tooltip:IsShown() and AddRewards(tooltip, questID) then
            tooltip:Show()
        end
    end)
end

function ns.HookTooltips()
    if ns.isForever then
        HookForever()
    else
        HookClassic()
    end
    HookQuestie()
end
