"""Loads the addon in Lua 5.1 with a stand-in for the game and QuestieDB, and checks what it shows.
Run: pip install lupa && python3 tests/test_addon.py"""
import pathlib
from lupa import lua51

ROOT = pathlib.Path(__file__).resolve().parent.parent

GAME = r"""
output = {}
function print(text) output[#output + 1] = text end
function wipe(t) for k in pairs(t) do t[k] = nil end end
function issecretvalue(v) return v == "secret" end
SlashCmdList = {}
Enum = { TooltipDataType = { Quest = 23 } }
function GetQuestID() return currentQuest end
function hooksecurefunc(owner, name, hook)
    if type(owner) == "string" then owner, name, hook = _G, owner, name end
    local original = assert(owner[name], name)
    owner[name] = function(...) local r = original(...) hook(...) return r end
end
function CreateFrame()
    local f = { events = {} }
    function f:RegisterEvent(e) self.events[e] = true end
    function f:UnregisterEvent(e) self.events[e] = nil end
    function f:SetScript(_, fn) self.run = fn end
    eventFrame = f
    return f
end
function Fire(event, ...) if eventFrame.events[event] then eventFrame.run(eventFrame, event, ...) end end

function GetBuildInfo() return "", "", "", version end
version = 16001

known = { [72] = "Stormwind", [69] = "Darnassus", [21] = "Booty Bay", [87] = "Bloodsail Buccaneers", [59] = "The Örder", [469] = "Alliance" }
C_Reputation = { GetFactionDataByID = function(id) return known[id] and { name = known[id] } end }
rewards = {
    [1] = { {47, 25}, {69, 25}, {72, 100}, {469, 25} },          -- friends of Stormwind, and a group
    [2] = { {21, 100}, {369, 50}, {87, -500} },                  -- a loss
    [3] = { {529, 10}, {2740, 6.25} },                           -- names from QuestieDB
    [4] = {},
    [5] = { {59, 50} },                                          -- "The" and a letter of two bytes
    [6] = { {69, 150}, {72, 150} },
    [7] = { {999999, 100} },                                     -- nobody knows this faction
}
function GetLibQuestieDB(contract, name)
    assert(contract == 6 and name == "HarmlessQuestRep")
    return { Quest = { reputationReward = function(id) return rewards[id] end },
             Enum = { factionIDs = { IRONFORGE = 47, GADGETZAN = 369, ARGENT_DAWN = 529, KIRIN_TOR_FOREVER = 2740 } } }
end

-- The rewards of a quest, as far as Blizzard's QuestInfo_Display touches the parts we use.
REPUTATION = "Reputation"
local function Widget(parent)
    local w = { shown = true, height = 12, width = 285, children = {}, regions = {}, points = {}, parent = parent }
    function w:Show() self.shown = true end
    function w:Hide() self.shown = false end
    function w:SetShown(s) assert(type(s) == "boolean") self.shown = s end
    function w:IsShown() return self.shown end
    function w:SetHeight(h) self.height = h end
    function w:GetHeight() return self.height end
    function w:SetWidth(n) self.width = n end
    function w:GetWidth() return self.width end
    function w:ClearAllPoints() self.points = {} end
    function w:SetPoint(point, ...) self.points[point] = { ... } end
    function w:GetPoint() local p = self.points.TOPLEFT return "TOPLEFT", p[1], p[2], p[3], p[4] end
    function w:SetParent(p) self.parent = p end
    function w:GetParent() return self.parent end
    function w:GetChildren() return unpack(self.children) end
    function w:GetRegions() return unpack(self.regions) end
    function w:CreateFontString() local r = Widget(self) self.regions[#self.regions + 1] = r return r end
    function w:SetText(s) self.text = s end
    function w:SetTexture() end
    function w:SetFontObject(f) self.font = f end
    function w:GetFontObject() return self.font end
    function w:SetTextColor(...) self.color = { ... } end
    function w:GetTextColor() return unpack(self.color) end
    function w:EnableMouse(on) self.mouse = on end
    return w
end
TEMPLATE_HEIGHTS = { SmallItemButtonTemplate = 30, LargeItemButtonTemplate = 41 }
function CreateReal(kind, name, parent, template)
    local w = Widget(parent)
    parent.children[#parent.children + 1] = w
    if template then
        w.height = assert(TEMPLATE_HEIGHTS[template], template)
        w.Name, w.Icon = Widget(w), Widget(w)
    end
    return w
end
local eventCreate = CreateFrame
function CreateFrame(kind, name, parent, ...)
    if parent then return CreateReal(kind, name, parent, ...) end
    return eventCreate()
end
local function RewardsFrame(headerHeight)
    local f = Widget()
    f.shown = false
    f.Header, f.ItemReceiveText, f.XPFrame = f:CreateFontString(), f:CreateFontString(), CreateReal("Button", nil, f)
    f.Header.height = headerHeight
    f.ItemReceiveText.font, f.ItemReceiveText.color = "font", { 0.9, 0.8, 0.7 }
    return f
end
MapQuestInfoRewardsFrame, QuestInfoRewardsFrame = RewardsFrame(1), RewardsFrame(18)
QuestInfoFrame, QuestInfoSpacerFrame, description = {}, Widget(), Widget()
QUEST_TEMPLATE_MAP_DETAILS, QUEST_TEMPLATE_MAP_REWARDS = { questLog = true }, { questLog = true, map = true }
QUEST_TEMPLATE_DETAIL = {}
C_QuestLog = { GetSelectedQuest = function() return selectedQuest end }
xp = {} -- quests that give experience, which is all the game's own rewards here
function QuestInfo_Display(template, parent)
    local f = template.map and MapQuestInfoRewardsFrame or QuestInfoRewardsFrame
    QuestInfoFrame.questLog, QuestInfoFrame.rewardsFrame = template.questLog, f
    if template == QUEST_TEMPLATE_MAP_DETAILS then MapQuestInfoRewardsFrame:Hide() return end
    local last = description
    if xp[template.questLog and selectedQuest or currentQuest] then
        f.ItemReceiveText:Show() f.XPFrame:Show() f:Show()
        f:SetHeight(60)
        f:SetParent(parent) f:ClearAllPoints() f:SetPoint("TOPLEFT", last, "BOTTOMLEFT", 0, -15)
        last = f.XPFrame
    else
        f:Hide()
    end
    if not template.map then
        QuestInfoSpacerFrame:ClearAllPoints()
        QuestInfoSpacerFrame:SetPoint("TOPLEFT", last, "BOTTOMLEFT", 0, -20)
    end
end
area = Widget()
area.Label = Widget()
details = {}
container = Widget(details)
container.RewardsFrame = area
scroll = { offset = 0, range = 0, scripts = {} }
function scroll:GetVerticalScroll() return self.offset end
function scroll:GetVerticalScrollRange() return self.range end
function scroll:HookScript(name, fn) self.scripts[name] = fn end
details.RewardsFrameContainer, details.ScrollFrame = container, scroll
QuestMapFrame = { DetailsFrame = details }
function details:SetRewardsHeight(height) area.height = height container.height = height area.Label:SetShown(xp[selectedQuest] ~= nil) end
function OpenQuest(id)
    selectedQuest = id
    QuestInfo_Display(QUEST_TEMPLATE_MAP_DETAILS, {})
    QuestInfo_Display(QUEST_TEMPLATE_MAP_REWARDS, area)
    local f = MapQuestInfoRewardsFrame
    QuestMapFrame.DetailsFrame:SetRewardsHeight(f:IsShown() and f:GetHeight() + 62 or 59)
end
-- What our part of a rewards frame shows.
function Shown(f)
    local block = f.children[#f.children]
    if not f.shown or not block.shown then return "" end
    local list = { block.regions[1].text }
    for _, tile in ipairs(block.children) do
        if tile.shown then list[#list + 1] = tile.Name.text end
    end
    return table.concat(list, "|"), block
end

function Tooltip()
    local t = { lines = {}, shows = 0 }
    function t:AddLine(s) self.lines[#self.lines + 1] = s end
    function t:AddDoubleLine(a, b) self.lines[#self.lines + 1] = a .. "=" .. b end
    function t:Show() self.shows = self.shows + 1 self.shown = true end
    function t:IsShown() return self.shown end
    function t:IsOwned(b) return self.owner == b end
    function t:SetText(s) self.lines = { s } end
    return t
end
GameTooltip = Tooltip()
EventRegistry = { RegisterCallback = function(_, event, fn, owner)
    assert(event == "QuestMapLogTitleButton.OnEnter") onEnter = function(...) fn(owner, ...) end end }
TooltipDataProcessor = { AddTooltipPostCall = function(kind, fn) assert(kind == 23) postCall = fn end }
"""

# Classic: only what exists there, so using a Forever function fails.
CLASSIC = r"""
C_Reputation, EventRegistry, TooltipDataProcessor, issecretvalue = nil
MapQuestInfoRewardsFrame, QuestInfoRewardsFrame, QuestMapFrame, QuestInfo_Display = nil
function GetFactionInfoByID(id) return known[id] end
function GameTooltip_SetDefaultAnchor(t, owner) t.owner = owner end
ItemRefTooltip = Tooltip()
function ItemRefTooltip:SetHyperlink() self.shown = not self.shown end
function GetQuestLogTitle(i)
    local q = log[i]
    if q then return q.title, 1, nil, q.header, nil, nil, 1, q.id end
end
offset = 0
local function Widget(text)
    local w = { text = text, shown = true }
    function w:SetText(s) self.text = s end
    function w:GetText() return self.text end
    function w:GetWidth() return self.width or 10 * #(self.text or "") end
    function w:SetWidth(n) self.width = n end
    function w:SetPoint(_, _, _, x) self.x = x end
    function w:SetShown(s) self.shown = s end
    function w:IsShown() return self.shown end
    return w
end
QuestLogDummyText = Widget()
function MakeButtons(prefix, count)
    local list = {}
    for i = 1, count do
        local b = Widget()
        local name = prefix .. i
        function b:GetName() return name end
        function b:GetID() return self.id or i end
        b.tag, b.normalText, b.check = Widget(), Widget(), Widget()
        _G[name], _G[name .. "Tag"], _G[name .. "NormalText"], _G[name .. "Check"] = b, b.tag, b.normalText, b.check
        list[i] = b
    end
    return list
end
rows = MakeButtons("QuestLogTitle", 3)
QuestLogListScrollFrame = {}
function QuestLogTitleButton_OnEnter() end
"""

ERA = """
version = 11509
QUESTS_DISPLAYED = 3
function FauxScrollFrame_GetOffset() return offset end
function QuestLog_Update()
    for i = 1, QUESTS_DISPLAYED do
        local q = log[i + offset]
        if q then
            rows[i].isHeader = q.header
            rows[i]:SetText("  " .. q.title)
            rows[i].tag:SetText(q.tag or "")
        end
    end
end
"""

MISTS = """
version = 50504
-- The same amounts as above, in codes.
rewards[1] = { {47, 2}, {69, 2}, {72, 33}, {469, 2} }
rewards[2] = { {21, 33}, {369, 28}, {87, -7} }
resizes = 0
function QuestLogTitleButton_Resize(b) resizes = resizes + 1 b.room = 299 - (b.tag.shown and b.tag:GetWidth() or 0) end
local function Update()
    for i = 1, 3 do
        local q = log[i + offset]
        if q then
            rows[i].id = i + offset
            rows[i].isHeader = q.header
            if q.header then rows[i].tag:SetShown(false) end
            rows[i].tag:SetText(q.tag or "")
            if q.tag then rows[i].tag:SetShown(true) end
            QuestLogTitleButton_Resize(rows[i])
        end
    end
end
QuestLog_Update = Update
Scroll = Update -- the scroll frame's own copy
"""

QUESTIE = r"""
Questie = { started = true }
modules = { QuestieLink = { CreateQuestTooltip = function() end },
            QuestieLib = { GetColoredQuestName = function(_, id, level) return "Quest " .. id .. tostring(level) end },
            TrackerData = { GetColoredQuestName = function(quest) return quest.name end } }
QuestieLoader = { ImportModule = function(_, name) return modules[name] end }
"""


def load(questie=False, saved=None, game=""):
    lua = lua51.LuaRuntime(encoding="utf-8")
    lua.execute(GAME)
    if game:
        lua.execute(CLASSIC + game)
    if questie:
        lua.execute(QUESTIE)
    ns = lua.table()
    if saved:
        lua.execute("QRepDB = " + saved)
    for line in (ROOT / "HarmlessQuestRep.toc").read_text().splitlines():
        if line.endswith(".lua"):
            chunk = lua.eval("function(source, name) return assert(loadstring(source, name)) end")
            chunk((ROOT / line).read_text(encoding="utf-8"), line)("HarmlessQuestRep", ns)
    before = set(lua.globals().keys())
    lua.execute('Fire("ADDON_LOADED", "SomethingElse") assert(QRepDB == nil or QRepDB.FACTION_LENGTH ~= 3) Fire("ADDON_LOADED", "HarmlessQuestRep")')
    assert set(lua.globals().keys()) - before <= {"QRepDB", "onEnter", "postCall"}, "leaked a global"
    return lua, ns


def test_tags():
    lua, ns = load()
    assert [ns.GetTag(i) for i in range(1, 9)] == ["Sto", "Boo+", "Arg+", None, "Örd", "Dar+", None, None]
    lua.execute("QRepDB.FACTION_LENGTH = 0")
    assert ns.GetTag(1) == "Stormwind" and ns.GetTag(5) == "Örder"


def test_rewards_on_map():
    lua, _ = load()
    lua.execute("""
        local f = MapQuestInfoRewardsFrame
        xp = { [1] = true, [2] = true, [4] = true }
        for _ = 1, 2 do -- opening it again must not add up
            OpenQuest(1)
            local text, block = Shown(f)
            assert(text == "Reputation:|+100 Stormwind|+25 Ironforge|+25 Darnassus", text)
            assert(block.height == 12 + 5 + 2 * 30 + 2 and block.points.TOPLEFT[2] == -65, block.height)
            assert(f.height == 60 + 5 + block.height and area.height == f.height + 62)
        end
        OpenQuest(4) assert(Shown(f) == "" and f.shown and f.height == 60)
        OpenQuest(2)
        local text, block = Shown(f)
        assert(text == "Reputation:|+100 Booty Bay|+50 Gadgetzan|-500 Bloodsail Buccaneers", text)
        assert(block.children[3].Name.color[2] == 0.3 and block.children[1].Name.color[2] == 1)
        -- Only reputation: the game hides the frame, with the last quest's rewards still in it.
        OpenQuest(3)
        assert(Shown(f) == "Reputation:|+10 Argent Dawn|+6 Kirin Tor")
        assert(not f.XPFrame.shown and not f.ItemReceiveText.shown and f.parent == area and f.points.TOPLEFT[4] == -52)
        assert(area.Label.shown and area.height == 1 + 5 + 12 + 5 + 30 + 62)
        -- Nothing at all.
        xp = {} OpenQuest(4) assert(not f.shown and not area.Label.shown and area.height == 59)
        xp = { [1] = true } OpenQuest(1) assert(f.XPFrame.shown and f.height == 60 + 5 + 79)
    """)


def test_map_rewards_scroll():
    lua, _ = load()
    lua.execute("""
        xp = { [1] = true, [4] = true }
        local full = 60 + 5 + 79 + 62
        OpenQuest(1) assert(container.height == full) -- all text fits
        scroll.range = 200
        OpenQuest(1) assert(container.height == 124)
        scroll.offset = 150 scroll.scripts.OnVerticalScroll() assert(container.height == full - 50)
        scroll.offset = 200 scroll.scripts.OnVerticalScroll() assert(container.height == full)
        scroll.offset = 0
        OpenQuest(4) assert(container.height == 60 + 62) -- no reputation: as the game made it
        container.parent = {} -- moved by another addon
        OpenQuest(1) assert(container.height == full)
    """)


def test_rewards_with_restyling_addon():
    lua, _ = load()
    lua.execute("""
        xp = { [1] = true }
        hooksecurefunc("QuestInfo_Display", function() MapQuestInfoRewardsFrame:SetHeight(40) end)
        OpenQuest(1)
        local _, block = Shown(MapQuestInfoRewardsFrame)
        assert(MapQuestInfoRewardsFrame.height == 40 + 5 + 79 and block.points.TOPLEFT[2] == -45)
    """)


def test_rewards_at_quest_giver():
    lua, _ = load()
    lua.execute("""
        local f, parent = QuestInfoRewardsFrame, {}
        xp = { [5] = true }
        currentQuest = 5 QuestInfo_Display(QUEST_TEMPLATE_DETAIL, parent)
        local text, block = Shown(f)
        assert(text == "Reputation:|+50 The Örder" and block.height == 12 + 5 + 41, text)
        assert(QuestInfoSpacerFrame.points.TOPLEFT[1] == block)
        currentQuest = 3 QuestInfo_Display(QUEST_TEMPLATE_DETAIL, parent)
        assert(Shown(f) == "Reputation:|+10 Argent Dawn|+6 Kirin Tor" and f.Header.shown)
        assert(f.parent == parent and f.points.TOPLEFT[1] == description and QuestInfoSpacerFrame.points.TOPLEFT[1] == block)
        currentQuest = 4 QuestInfo_Display(QUEST_TEMPLATE_DETAIL, parent)
        assert(not f.shown and QuestInfoSpacerFrame.points.TOPLEFT[1] == description)
    """)


def test_tooltips():
    lua, _ = load()
    lua.execute("""
        onEnter({}, 1)
        assert(table.concat(GameTooltip.lines, "|") == " |Reputation:|Stormwind=+100|Ironforge=+25|Darnassus=+25", table.concat(GameTooltip.lines, "|"))
        assert(GameTooltip.shows == 1)
        onEnter({}, 4) assert(GameTooltip.shows == 1)
        local t = Tooltip() postCall(t, { id = 2 })
        assert(t.lines[5] == "Bloodsail Buccaneers=-500")
        t = Tooltip() postCall(t, { id = "secret" }) postCall(t, {}) assert(#t.lines == 0)
        SlashCmdList.QREP("tooltip") postCall(t, { id = 2 }) assert(#t.lines == 0)
    """)


def test_questie():
    lua, _ = load(questie=True)
    lua.execute("""
        local t = Tooltip()
        modules.QuestieLink:CreateQuestTooltip("questie:1:0", t) assert(#t.lines == 5)
        local name = modules.QuestieLib:GetColoredQuestName(1, true)
        assert(name == "Quest 1true |cFFFFFFFF[Sto]|r", name)
        assert(modules.QuestieLib:GetColoredQuestName(4, true) == "Quest 4true")
        assert(modules.TrackerData.GetColoredQuestName({ Id = 2, name = "Boat" }) == "Boat |cFFFFFFFF[Boo+]|r")
        SlashCmdList.QREP("tt")
        assert(modules.QuestieLib:GetColoredQuestName(1, true) == "Quest 1true")
    """)


def test_quest_giver_and_commands():
    lua, _ = load(saved="{ FACTION_LENGTH = 4, SHOW_TOOLTIP = false }")
    lua.execute("""
        currentQuest = 3 Fire("QUEST_DETAIL")
        assert(table.concat(output, "|") == "Rep Reward:|Argent Dawn: +10|Kirin Tor: +6", table.concat(output, "|"))
        currentQuest = 4 Fire("QUEST_COMPLETE") assert(#output == 3)
        assert(QRepDB.FACTION_LENGTH == 4 and QRepDB.SHOW_TOOLTIP == false)
        SlashCmdList.QREP("taglength x") SlashCmdList.QREP("") SlashCmdList.QREP("taglength -2")
        assert(QRepDB.FACTION_LENGTH == 0)
    """)


LOG = """
    log = { { title = "Elwynn", header = true }, { title = "Elite", id = 1, tag = "(Elite)" }, { title = "Boat", id = 2 },
            { title = "Nothing", id = 4 } }
"""


def test_classic_era_quest_log():
    lua, _ = load(game=ERA)
    lua.execute(LOG + """
        QuestLog_Update()
        assert(rows[1].tag.text == "")
        assert(rows[2].tag.text == "(Elite) [Sto]" and rows[2].normalText.width == 260 - 130)
        assert(rows[3].tag.text == "[Boo+]" and rows[3].check.x == 60 + 24)
        SlashCmdList.QREP("taglength 5") assert(rows[3].tag.text == "[Booty+]")
        offset = 1 QuestLog_Update()
        assert(rows[1].tag.text == "(Elite) [Storm]" and rows[3].tag.text == "" and rows[3].normalText.width == 260)
    """)


def test_questlogex():
    lua, _ = load(game=ERA)
    lua.execute(LOG + """
        QuestLogEx = { db = { global = { maxQuestsDisplayed = 4 } } }
        QuestLogExListScrollFrame = {}
        local wide = MakeButtons("QuestLogExTitle", 4)
        QuestLog_Update()
        assert(wide[2].tag.text == "[Sto]" and rows[2].tag.text == "(Elite) [Sto]")
    """)


def test_mists_quest_log():
    lua, _ = load(game=MISTS)
    lua.execute(LOG + """
        for _, update in ipairs({ QuestLog_Update, Scroll, Scroll }) do
            offset = 0 resizes = 0 update()
            assert(rows[1].tag.text == "" and not rows[1].tag.shown and resizes == 5)
            assert(rows[2].tag.text == "(Elite) [Sto]" and rows[2].room == 299 - 130)
            assert(rows[3].tag.text == "[Boo+]" and rows[3].tag.shown)
            offset = 1 update()
            assert(rows[1].tag.text == "(Elite) [Sto]" and rows[1].tag.shown and not rows[3].tag.shown)
        end
        SlashCmdList.QREP("tl 0") assert(rows[1].tag.text == "(Elite) [Stormwind]")
    """)


def test_mists_amounts():
    lua, ns = load(game=MISTS)
    lua.execute("rewards = { { {72, 5}, {69, -6}, {47, 300} } }")
    assert [(r.name, r.amount) for r in ns.GetRewards(1).values()] == [("Ironforge", 300), ("Stormwind", 250), ("Darnassus", -350)]


def test_classic_tooltips():
    for game in (ERA, MISTS):
        lua, _ = load(game=game)
        lua.execute(LOG + """
            QuestLog_Update()
            QuestLogTitleButton_OnEnter(rows[1]) assert(not GameTooltip.shown)
            QuestLogTitleButton_OnEnter(rows[2])
            assert(table.concat(GameTooltip.lines, "|") == "Elite| |Reputation:|Stormwind=+100|Ironforge=+25|Darnassus=+25")
            GameTooltip:SetText("Party") QuestLogTitleButton_OnEnter(rows[2]) assert(GameTooltip.lines[1] == "Party" and #GameTooltip.lines == 6)
            ItemRefTooltip:SetHyperlink("quest:1:10") assert(#ItemRefTooltip.lines == 5)
            ItemRefTooltip:SetHyperlink("quest:1:10") assert(#ItemRefTooltip.lines == 5 and not ItemRefTooltip.shown)
            ItemRefTooltip:SetHyperlink("item:1") assert(#ItemRefTooltip.lines == 5)
            currentQuest = 1 Fire("QUEST_DETAIL") assert(output[2] == "Stormwind: +100")
        """)


def test_classic_with_questie():
    lua, _ = load(questie=True, game=ERA)
    lua.execute("""
        ItemRefTooltip:SetHyperlink("quest:1:10") assert(#ItemRefTooltip.lines == 0)
        modules.QuestieLink:CreateQuestTooltip("questie:1:0", ItemRefTooltip) assert(#ItemRefTooltip.lines == 5)
    """)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
