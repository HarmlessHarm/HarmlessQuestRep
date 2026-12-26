# Harmless Quest Rep Rewards

A World of Warcraft addon that shows which reputation your quests give. It works in Forever, Classic Era (also Hardcore and Season of Discovery), Burning Crusade Classic, Wrath (Titan Reforged) and Mists of Pandaria Classic.

- **Quest rewards (Forever):** all reputation, with amounts, below the other rewards when you open a quest in the quest log or in the game's quest giver window.
- **Quest log (Classic versions):** a short tag behind each quest, such as `[Sto]` for Stormwind. A `+` means the quest changes more than one reputation. The smaller share that friendly factions get, such as Ironforge with Stormwind, doesn't count for the `+`.
- **Tooltips:** all reputation, with amounts, when you point at a quest in the quest log or click a quest link in chat. With [Questie](https://www.curseforge.com/wow/addons/questie), its quest names get the tag too.
- **Chat:** the reputation is printed when you're offered a quest and when you can hand it in.

Amounts don't include bonuses, such as those from Legacy perks or the human racial.

It needs [QuestieDB](https://www.curseforge.com/wow/addons/questiedb), which you already have if you use Questie.

## Commands

| Command | What it does |
|---|---|
| `/qr tooltip` | Turns reputation in tooltips on or off |
| `/qr taglength 5` | Shows 5 letters of the faction name in the tag. `0` shows the whole name |

## Development

- `python3 tests/test_addon.py` tests the addon outside the game (needs `pip install lupa`).
- `python3 package.py` builds the zip in `dist/`.
- `icon/` holds the store logo and the source of `Icon.tga`.

## Credits

- The Questie team, for QuestieDB.
- KindredTwitch, whose [Quest XP Tracker](https://www.curseforge.com/wow/addons/quest-xp-tracker) gave the idea of tags in the quest log.
- SevenEuros, whose [QuestRep](https://www.curseforge.com/wow/addons/questrep) database earlier versions used.
