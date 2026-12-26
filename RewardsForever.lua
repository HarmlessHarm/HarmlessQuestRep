-- WoW Forever: adds reputation to the rewards of a quest, in the quest log and at quest givers.
local _, ns = ...
if not ns.isForever then return end

local SECTION_GAP, ROW_GAP = 5, 2 -- the same as between the game's own rewards

local blocks = {} -- the game's rewards frame -> our part at the bottom of it

local function CreateBlock(rewardsFrame, template, columnGap)
    local block = CreateFrame("Frame", nil, rewardsFrame)
    block.template, block.columnGap, block.tiles = template, columnGap, {}
    block.header = block:CreateFontString(nil, "BACKGROUND")
    block.header:SetFontObject(rewardsFrame.ItemReceiveText:GetFontObject())
    block.header:SetPoint("TOPLEFT")
    block.header:SetText(REPUTATION .. ":")
    block:SetWidth(rewardsFrame:GetWidth())
    blocks[rewardsFrame] = block
    return block
end

local function GetTile(block, index)
    local tile = block.tiles[index]
    if not tile then
        tile = CreateFrame("Button", nil, block, block.template)
        tile:EnableMouse(false)
        if block.template == "SmallItemButtonTemplate" then
            tile.Name:SetWidth(96) -- The box has room for a little more than the template uses.
        end
        tile.Icon:SetTexture("Interface\\AddOns\\HarmlessQuestRep\\Icon")
        if index == 1 then
            tile:SetPoint("TOPLEFT", block.header, "BOTTOMLEFT", 0, -SECTION_GAP)
        elseif index % 2 == 0 then
            tile:SetPoint("TOPLEFT", block.tiles[index - 1], "TOPRIGHT", block.columnGap, 0)
        else
            tile:SetPoint("TOPLEFT", block.tiles[index - 2], "BOTTOMLEFT", 0, -ROW_GAP)
        end
        block.tiles[index] = tile
    end
    return tile
end

local function GetShownRewards()
    return ns.GetRewards(QuestInfoFrame.questLog and C_QuestLog.GetSelectedQuest() or GetQuestID())
end

-- Fills the block and returns its height.
local function Fill(block, rewards)
    -- The game picks a light or a dark color, to fit the background.
    block.header:SetTextColor(block:GetParent().ItemReceiveText:GetTextColor())
    for index, reward in ipairs(rewards) do
        local tile = GetTile(block, index)
        tile.Name:SetText(ns.FormatAmount(reward.amount) .. " " .. reward.name)
        if reward.amount < 0 then
            tile.Name:SetTextColor(1, 0.3, 0.3)
        else
            tile.Name:SetTextColor(1, 1, 1)
        end
        tile:Show()
    end
    for index = #rewards + 1, #block.tiles do
        block.tiles[index]:Hide()
    end
    local rows = math.ceil(#rewards / 2)
    return block.header:GetHeight() + SECTION_GAP + rows * block.tiles[1]:GetHeight() + (rows - 1) * ROW_GAP
end

-- The game, or an addon that changes its looks, sets the height after placing all rewards.
-- That is where our part goes, and the frame has to grow by as much.
local resizing
local function AfterSetHeight(rewardsFrame, height)
    if resizing then return end
    local block = blocks[rewardsFrame]
    local rewards = GetShownRewards()
    block:SetShown(rewards ~= nil)
    if not rewards then return end

    local blockHeight = Fill(block, rewards)
    block:SetHeight(blockHeight)
    block:SetPoint("TOPLEFT", 0, -height - SECTION_GAP)
    resizing = true
    rewardsFrame:SetHeight(height + SECTION_GAP + blockHeight)
    resizing = false
end

-- The game hides the whole frame when a quest gives nothing it knows of. It then leaves the rewards
-- of the previous quest in there. The next quest that has them shows them again.
local function ShowEmptyFrame(rewardsFrame)
    for _, part in ipairs({ rewardsFrame:GetChildren() }) do
        part:Hide()
    end
    for _, part in ipairs({ rewardsFrame:GetRegions() }) do
        if part ~= rewardsFrame.Header then part:Hide() end
    end
    rewardsFrame.Header:Show()
    rewardsFrame:Show()
    rewardsFrame:SetHeight(rewardsFrame.Header:GetHeight()) -- AfterSetHeight does the rest.
end

local function AfterDisplay(template, parent)
    if template == QUEST_TEMPLATE_MAP_DETAILS then return end -- The rewards come in a second call.
    local rewardsFrame = QuestInfoFrame.rewardsFrame
    local block = blocks[rewardsFrame]
    if not block or not GetShownRewards() then return end

    local onMap = template == QUEST_TEMPLATE_MAP_REWARDS
    if not rewardsFrame:IsShown() then
        rewardsFrame:SetParent(parent)
        rewardsFrame:ClearAllPoints()
        if onMap then
            rewardsFrame:SetPoint("TOPLEFT", parent, "TOPLEFT", 12, -52) -- as in QUEST_TEMPLATE_MAP_REWARDS
        else
            local _, above = QuestInfoSpacerFrame:GetPoint(1)
            rewardsFrame:SetPoint("TOPLEFT", above, "BOTTOMLEFT", 0, -10)
        end
        ShowEmptyFrame(rewardsFrame)
    end
    if not onMap then
        -- The space at the end of the text, which the window scrolls to.
        QuestInfoSpacerFrame:ClearAllPoints()
        QuestInfoSpacerFrame:SetPoint("TOPLEFT", block, "BOTTOMLEFT", 0, -10)
    end
end

-- The rewards next to the map cover the end of the text, and slide up as you scroll down. The game only
-- does that with two or more rows of its own rewards. With reputation there can be more rows than it knows of.
local function FitContainer(details)
    local container = details.RewardsFrameContainer
    if not (MapQuestInfoRewardsFrame:IsShown() and blocks[MapQuestInfoRewardsFrame]:IsShown()) then return end
    if container:GetParent() ~= details then return end -- An addon has moved it into the text.
    local toScroll = details.ScrollFrame:GetVerticalScrollRange() - details.ScrollFrame:GetVerticalScroll()
    local fullHeight = container.RewardsFrame:GetHeight()
    -- 124 is the game's own minimum: the first row, and a hint that there is more.
    container:SetHeight(math.min(fullHeight, math.max(124, fullHeight - toScroll)))
end

function ns.HookQuestLog()
    CreateBlock(MapQuestInfoRewardsFrame, "SmallItemButtonTemplate", 8)
    CreateBlock(QuestInfoRewardsFrame, "LargeItemButtonTemplate", 1)
    for rewardsFrame in pairs(blocks) do
        hooksecurefunc(rewardsFrame, "SetHeight", AfterSetHeight)
    end
    hooksecurefunc("QuestInfo_Display", AfterDisplay)

    local details = QuestMapFrame.DetailsFrame
    -- The game leaves out the "Rewards" title when it has no rewards of its own.
    hooksecurefunc(details, "SetRewardsHeight", function()
        if MapQuestInfoRewardsFrame:IsShown() then
            details.RewardsFrameContainer.RewardsFrame.Label:Show()
        end
        FitContainer(details)
    end)
    details.ScrollFrame:HookScript("OnVerticalScroll", function() FitContainer(details) end)
    details.ScrollFrame:HookScript("OnScrollRangeChanged", function() FitContainer(details) end)
end
