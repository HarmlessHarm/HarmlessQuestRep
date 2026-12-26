-- WoW Forever: adds the reputation tag to the quests in the quest log, next to the map.
local _, ns = ...
if not ns.isForever then return end

local tagged = {} -- quest button -> the tag the game itself put there, such as "(Elite)", or false

local function TagButton(button)
    local blizzardTag = tagged[button]
    local rep = ns.GetTag(button.questID)
    local text = blizzardTag or ""
    if rep then
        text = (blizzardTag and blizzardTag .. " " or "") .. "[" .. rep .. "]"
    end
    button.TagText:SetText(text)
    button.TagText:SetShown(text ~= "")
    if rep then
        -- The game has already placed everything below the title, so a title with less room
        -- gets cut off instead of taking an extra line. Its tooltip has the full title.
        button.Text:SetMaxLines(button.Text:GetNumLines())
        button.Text:SetPoint("RIGHT", button.TagText, "LEFT", -4, 0)
    end
end

-- The game reuses its buttons and is about to measure the titles again.
local function BeforeUpdate()
    for button in pairs(tagged) do
        button.Text:SetMaxLines(0)
    end
    wipe(tagged)
end

local function AfterUpdate()
    for button in QuestScrollFrame.titleFramePool:EnumerateActive() do
        tagged[button] = button.TagText:IsShown() and button.TagText:GetText() or false
        TagButton(button)
    end
end

-- Shows a new tag length right away.
function ns.RefreshQuestLog()
    for button in pairs(tagged) do
        TagButton(button)
    end
end

function ns.HookQuestLog()
    -- QuestLogQuests_Update calls ResetLayoutIndex before it fills the first button.
    hooksecurefunc(QuestMapFrame, "ResetLayoutIndex", BeforeUpdate)
    hooksecurefunc("QuestLogQuests_Update", AfterUpdate)
end
