# Harmless Quest Rep Rewards

A World of Warcraft addon that shows which reputation a quest gives (`/qr`). One version covers Forever, Classic Era, Burning Crusade, Wrath (Titan Reforged) and Mists. The repo root is the addon folder. Reputation data comes from the QuestieDB addon, which is required. See [README.md](README.md).

- `python3 tests/test_addon.py` tests the addon outside the game (needs `pip install lupa`).
- `python3 package.py` builds a zip in `dist/` for trying it locally.

## Releasing on CurseForge

After the one-time setup below, CurseForge builds and publishes the zip itself when a tag is pushed, using `.pkgmeta`. A pushed tag goes out to players, so **only push one when Harm asks for a release**.

1. Raise `## Version` in `HarmlessQuestRep.toc` and add the same version to `CHANGELOG.md`. Merge to `master`.
2. Tag that commit on `master` and push the tag: `git tag 1.1.2 && git push origin 1.1.2`.
3. The tag name sets the release type: `alpha` in the name is Alpha, `beta` is Beta, anything else is a full Release. 1.1.0 and 1.1.1 went out as Beta, for example `1.1.2-beta`.
4. Check the new file on CurseForge: release type, game version and changelog. The game version should follow `## Interface`.

- **New files in the repo ship to players** unless they are in the `ignore` list of `.pkgmeta`. Add anything that isn't part of the addon there. Files starting with a dot are always left out.
- The addons it needs are listed in `.pkgmeta` too. Keep them the same as `## Dependencies` in the `.toc`.
- `## Interface` lists several games. Check that CurseForge shows all of them on the new file.
- Don't also upload the same version by hand: that makes a duplicate file.
- One-time setup, done by Harm: in the project's Source settings on authors.curseforge.com, choose this Git repository and package tags only. Then add a GitHub webhook with payload URL `https://www.curseforge.com/api/projects/<project ID>/package?token=<API token>` and the other settings left at their defaults. The token is a secret: never put it in the repo. [CurseForge's guide](https://support.curseforge.com/support/solutions/articles/9000197281-automatic-packaging).
