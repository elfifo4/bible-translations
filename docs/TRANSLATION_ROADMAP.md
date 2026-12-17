# Translation language roadmap

Last reviewed: 2026-12-17. This is the agreed priority order for downloadable Tanakh translations, not the app interface localization roadmap. Hebrew remains the canonical source and is not an additional translation target.

| Priority | Language | BCP 47 | Edition(s) | Status |
|---:|---|---|---|---|
| 1 | English (אנגלית) | en | JPS 1917, Berean Standard Bible OT | v1 published and verified |
| 2 | Spanish (ספרדית) | es | Reina-Valera 1909 (rv1909) | v1 published and verified |
| 3 | Brazilian Portuguese (פורטוגזית ברזילאית) | pt-BR | Bíblia Livre (2018; porbr2018), candidate | Next; dry run and task prompt prepared, no production release confirmed |
| 4 | French (צרפתית) | fr | Louis Segond 1910, candidate | Planned |
| 5 | Russian (רוסית) | ru | Russian Synodal Bible, candidate | Planned |
| 6 | German (גרמנית) | de | To be selected | Planned |
| 7 | Italian (איטלקית) | it | To be selected | Planned |

## Execution

- The order above is the agreed expansion order. Update the status when an edition actually passes the release gates and is verified live; the [production manifest](https://elfifo4.github.io/bible-translations/manifest.json) is authoritative for availability.
- Next task: [Brazilian Portuguese](prompts/ADD_BRAZILIAN_PORTUGUESE_TRANSLATION.md). Use the reusable [add-bible-translation skill](../.agents/skills/add-bible-translation/SKILL.md) for each new edition.
- Edition candidates are not approvals: independently verify source, edition, redistribution/commercial-use rights, attribution, exact Hebrew verse mapping and release checks before publication. Brazilian Portuguese specifically requires CC BY attribution review. Do not add European Portuguese as part of the pt-BR task.
- Preserve the common [consumer contract](FORMAT.md), 929 chapters and 23,202 Hebrew target verse IDs. Keep released versions immutable and use the shared catalog. Verse partition enrichment is a separate quality-gated v2 track; an approved v1 need not wait for it.
- Do not start a new language solely because it is listed here. No new edition or app changes are authorized by this roadmap.
