"""Shared immutable BDL v1 attribution for payload, catalog and public notice."""
from build import ROOT
from bdl_source import SOURCE_URL,SOURCE_SHA
import json

CREDITS_PATH="bdl/v1/credits.txt"
CREDITS_URL="https://elfifo4.github.io/bible-translations/"+CREDITS_PATH
LICENSE_URL="https://creativecommons.org/licenses/by-sa/4.0/"
DISPLAY_LICENSE=("CC BY-SA 4.0 "+LICENSE_URL+" Door43 World Missions Community / Wycliffe Associates. "
                 "Original work available at https://door43.org/. Adapted: Hebrew numbering, 2SA 17:5–7 and PSA 49:1 restored. "
                 "Credits: "+CREDITS_URL)
def notice():
    a=json.loads((ROOT/"docs/BDL_OFFICIAL_SOURCE_AUDIT.json").read_bytes())
    return "\n".join([
        "Bíblia Desbloqueada Literal — BDL v1 (Brazilian Portuguese Tanakh adaptation)",
        "Original edition: "+a["version"]+" ("+a["issued"]+")",
        "Creator: "+a["creator"],"Publisher: "+a["publisher"],
        a["requiredAttribution"],
        "Licensed under Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0).",
        LICENSE_URL, "Legal code: "+LICENSE_URL+"legalcode",
        "Official source: "+a["officialSource"],
        "Official pinned revision: "+a["officialRevision"],
        "Original license: "+a["officialSource"]+"/raw/commit/"+a["officialRevision"]+"/LICENSE.md",
        "Pinned USFX mirror: "+SOURCE_URL,"Source SHA-256: "+SOURCE_SHA,
        "Adaptation by bible-translations (Elad Finish): Tanakh selection, Hebrew versification, verse boundary splits/joins, whitespace normalization; source footnotes, interludes and headings preserved separately. Three source-only variants retained separately. Restored 2 Samuel 17:5–7 from historical BDL revision 539d1c6294327968209784a1397d6fe001895c55 in pinned mirror. Psalm 49:1 restored editorially using identical Hebrew superscription and BDL Psalm 47:1; original Psalm 49 opening preserved as Hebrew 49:2. No new translation was written.",
        "Adapted text is distributed under CC BY-SA 4.0, without additional restrictions. No endorsement by original authors is implied. No warranties are given.",
        "Full credits: "+CREDITS_URL,
        "", "Original contributors (as supplied):",*a["contributors"],
        "", "Original checking entities (as supplied):",*a["checkingEntity"],""
    ])
