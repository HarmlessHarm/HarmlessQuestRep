"""Builds dist/HarmlessQuestRep-<version>.zip, ready for CurseForge or the AddOns folder.
Run: python3 package.py"""
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
NAME = "HarmlessQuestRep"

toc = (ROOT / f"{NAME}.toc").read_text(encoding="utf-8")
version = re.search(r"^## Version: (.+)$", toc, re.M)[1].strip()
files = [f"{NAME}.toc", *re.findall(r"^\w+\.lua$", toc, re.M), "Icon.tga", "LICENSE.md", "CHANGELOG.md"]

target = ROOT / "dist" / f"{NAME}-{version}.zip"
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for file in files:
        archive.write(ROOT / file, f"{NAME}/{file}")
print(target)
