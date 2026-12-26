-- Which reputation a quest gives, and how to write it down.
-- The numbers come from the QuestieDB addon, which keeps up with WoW Forever.
local addonName, ns = ...

local db
if GetLibQuestieDB then
    db = GetLibQuestieDB(6, addonName) -- QuestieDB itself tells the player when an update is needed.
else
    print("Harmless Quest Rep Rewards needs a newer QuestieDB. Please update QuestieDB.")
end

-- Groups in the reputation window. They have no standing of their own.
local GROUPS = {
    [67] = true, -- Horde
    [169] = true, -- Steamwheedle Cartel
    [469] = true, -- Alliance
    [891] = true, -- Alliance Forces
    [892] = true, -- Horde Forces
}

local fallbackNames
-- The game only names some factions before you have met them. QuestieDB has a key for most, such as ARGENT_DAWN.
local function FallbackName(factionID)
    if not fallbackNames then
        fallbackNames = {}
        for key, id in pairs(db.Enum.factionIDs) do
            local name = key:gsub("_FOREVER$", ""):gsub("_", " "):lower()
            fallbackNames[id] = name:gsub("(%a)(%a*)", function(first, rest)
                return first:upper() .. rest
            end)
        end
    end
    return fallbackNames[factionID]
end

local function FactionName(factionID)
    local data = C_Reputation.GetFactionDataByID(factionID)
    if data and data.name and data.name ~= "" then
        return data.name
    end
    return FallbackName(factionID)
end

-- Returns a list of { name, amount }, biggest gain first and losses last, or nil when the quest gives none.
function ns.GetRewards(questID)
    local pairsFromDB = db and questID and db.Quest.reputationReward(questID)
    if not pairsFromDB then return end

    local rewards = {}
    for index, pair in ipairs(pairsFromDB) do
        local factionID, amount = pair[1], pair[2]
        -- The game rounds towards zero: 6.25 is shown as 6.
        amount = amount < 0 and math.ceil(amount) or math.floor(amount)
        local name = not GROUPS[factionID] and amount ~= 0 and FactionName(factionID)
        if name then
            rewards[#rewards + 1] = { name = name, amount = amount, index = index }
        end
    end
    if #rewards == 0 then return end

    table.sort(rewards, function(a, b)
        if a.amount ~= b.amount then return a.amount > b.amount end
        return a.index < b.index
    end)
    return rewards
end

-- The first `length` letters. Letters outside English take more than one byte.
local function Shorten(text, length)
    if length <= 0 then return text end
    local letters = {}
    for letter in text:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
        letters[#letters + 1] = letter
        if #letters == length then break end
    end
    return table.concat(letters)
end

-- A short tag such as "Sto", or "Boo+" when the quest changes more than one reputation.
-- Friends of the main faction get up to half of its reputation. That happens on most quests, so it adds no "+".
function ns.GetTag(questID)
    local rewards = ns.GetRewards(questID)
    if not rewards then return end

    local main = rewards[1]
    local tag = Shorten(main.name:gsub("^The ", ""), QRepDB.FACTION_LENGTH)
    for i = 2, #rewards do
        local amount = rewards[i].amount
        if amount < 0 or amount > main.amount / 2 then
            return tag .. "+"
        end
    end
    return tag
end

function ns.FormatAmount(amount)
    return amount > 0 and "+" .. amount or tostring(amount)
end
