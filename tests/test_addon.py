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

-- The quest log, as far as Blizzard's QuestLogQuests_Update touches the parts we use.
local function Text()
    local t = { shown = false, max = 0, lines = 1 }
    function t:SetText(s) self.text = s end
    function t:GetText() return self.text end
    function t:SetShown(s) self.shown = s end
    function t:IsShown() return self.shown end
    function t:SetMaxLines(n) self.max = n end
    function t:GetNumLines() return self.lines end
    function t:SetPoint(_, to) self.right = to end
    return t
end
buttons = { { Text = Text(), TagText = Text() }, { Text = Text(), TagText = Text() } }
QuestScrollFrame = { titleFramePool = { EnumerateActive = function() return pairs(active) end } }
QuestMapFrame = { ResetLayoutIndex = function() end }
function QuestLogQuests_Update()
    active = {}
    QuestMapFrame:ResetLayoutIndex()
    for i, quest in ipairs(log) do
        local b = buttons[i]
        assert(b.Text.max == 0, "title limit was not cleared before Blizzard measures")
        b.questID = quest[1]
        b.TagText:SetShown(quest[2] ~= nil)
        if quest[2] then b.TagText:SetText(quest[2]) end
        b.Text:SetPoint("RIGHT", "storyline")
        active[b] = true
    end
end

function Tooltip()
    local t = { lines = {}, shows = 0 }
    function t:AddLine(s) self.lines[#self.lines + 1] = s end
    function t:AddDoubleLine(a, b) self.lines[#self.lines + 1] = a .. "=" .. b end
    function t:Show() self.shows = self.shows + 1 end
    return t
end
GameTooltip = Tooltip()
EventRegistry = { RegisterCallback = function(_, event, fn, owner)
    assert(event == "QuestMapLogTitleButton.OnEnter") onEnter = function(...) fn(owner, ...) end end }
TooltipDataProcessor = { AddTooltipPostCall = function(kind, fn) assert(kind == 23) postCall = fn end }
"""

QUESTIE = r"""
Questie = { started = true }
modules = { QuestieLink = { CreateQuestTooltip = function() end },
            QuestieLib = { GetColoredQuestName = function(_, id, level) return "Quest " .. id .. tostring(level) end },
            TrackerData = { GetColoredQuestName = function(quest) return quest.name end } }
QuestieLoader = { ImportModule = function(_, name) return modules[name] end }
"""


def load(questie=False, saved=None):
    lua = lua51.LuaRuntime(encoding="utf-8")
    lua.execute(GAME)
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


def test_quest_log():
    lua, _ = load()
    lua.execute("""
        log = { { 1, "(Elite)" }, { 2 } }
        QuestLogQuests_Update() QuestLogQuests_Update()
        local a, b = buttons[1], buttons[2]
        assert(a.TagText.text == "(Elite) [Sto]" and a.Text.right == a.TagText and a.Text.max == 1)
        assert(b.TagText.text == "[Boo+]" and b.TagText.shown)
        SlashCmdList.QREP("taglength 5")
        assert(a.TagText.text == "(Elite) [Storm]" and b.TagText.text == "[Booty+]")
        log = { { 4, "(Elite)" }, { 4 } }           -- the same buttons, now for quests without reputation
        QuestLogQuests_Update()
        assert(a.TagText.text == "(Elite)" and a.TagText.shown and a.Text.right == "storyline")
        assert(not b.TagText.shown and b.Text.max == 0)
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


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
