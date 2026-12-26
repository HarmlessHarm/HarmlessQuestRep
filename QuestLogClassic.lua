-- Classic: adds the reputation tag to the quests in the classic quest log window.
-- Classic Era and Burning Crusade have a fixed list of titles. Wrath and later have one that scrolls smoothly.
local _, ns = ...
if ns.isForever then return end

local tagged = {} -- title button -> { questID, tag the game itself put there, function that writes the tag }

local function Text(questID, gameTag)
    local rep = ns.GetTag(questID)
    if not rep then return gameTag end
    return (gameTag ~= "" and gameTag .. " " or "") .. "[" .. rep .. "]"
end

-- Shows a new tag length right away.
function ns.RefreshQuestLog()
    for button, quest in pairs(tagged) do
        quest.write(button, quest.questID, quest.gameTag)
    end
end

-- Returns the title and id of the quest a button shows, or nothing for a zone name.
function ns.GetQuestOnButton(button)
    if button.isHeader then return end
    local index = button:GetID()
    if not QuestLogTitleButton_Resize then
        index = index + FauxScrollFrame_GetOffset(QuestLogListScrollFrame)
    end
    local title, _, _, isHeader, _, _, _, questID = GetQuestLogTitle(index)
    if title and not isHeader then
        return title, questID
    end
end

----- Classic Era and Burning Crusade -----

local TITLE_WIDTH = 275 - 15 -- What the game leaves for a title and its tag.

local function WriteFixed(button, questID, gameTag)
    local name = button:GetName()
    local tag = _G[name .. "Tag"]
    tag:SetText(Text(questID, gameTag))

    -- The title gets the room the tag leaves, as the game does for its own tags.
    local room = TITLE_WIDTH - tag:GetWidth()
    _G[name .. "NormalText"]:SetWidth(room)

    -- The check mark of a tracked quest stands right behind the title.
    local check = _G[name .. "Check"]
    if check:IsShown() then
        QuestLogDummyText:SetText(button:GetText())
        check:SetPoint("LEFT", button, "LEFT", math.min(QuestLogDummyText:GetWidth(), room) + 24, 0)
    end
end

local function UpdateFixed(frameName, count)
    local offset = FauxScrollFrame_GetOffset(_G[frameName .. "ListScrollFrame"])
    for i = 1, count do
        local button = _G[frameName .. "Title" .. i]
        if not button then return end
        local title, _, _, isHeader, _, _, _, questID = GetQuestLogTitle(i + offset)
        tagged[button] = nil
        if title and not isHeader then
            local gameTag = _G[button:GetName() .. "Tag"]:GetText() or ""
            tagged[button] = { questID = questID, gameTag = gameTag, write = WriteFixed }
            WriteFixed(button, questID, gameTag)
        end
    end
end

----- Wrath, Cataclysm and Mists -----

local resizing = false

local function WriteSmooth(button, questID, gameTag)
    local text = Text(questID, gameTag)
    button.tag:SetText(text)
    button.tag:SetShown(text ~= "")
    -- Fits the title in the room the tag leaves.
    resizing = true
    QuestLogTitleButton_Resize(button)
    resizing = false
end

-- The game calls this for each button, as the last step of filling it. QuestLog_Update can't be
-- hooked here: the scroll frame keeps its own copy of it, so scrolling would drop the tags.
local function AfterResize(button)
    if resizing then return end
    tagged[button] = nil
    local _, questID = ns.GetQuestOnButton(button)
    if questID then
        local gameTag = button.tag:GetText() or ""
        tagged[button] = { questID = questID, gameTag = gameTag, write = WriteSmooth }
        WriteSmooth(button, questID, gameTag)
    end
end

function ns.HookQuestLog()
    if QuestLogTitleButton_Resize then
        hooksecurefunc("QuestLogTitleButton_Resize", AfterResize)
        return
    end

    hooksecurefunc("QuestLog_Update", function()
        UpdateFixed("QuestLog", QUESTS_DISPLAYED)
        if QuestLogEx and QuestLogEx.db then
            UpdateFixed("QuestLogEx", QuestLogEx.db.global.maxQuestsDisplayed)
        end
    end)
end
