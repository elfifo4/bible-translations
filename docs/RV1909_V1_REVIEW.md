# RV1909 v1 release review — 2026-12-17

Scope: full-verse bilingual reading only, schema 1. No partition metadata, no game eligibility and no v2 approval. The owner authorized completion and release of v1. This is model-assisted review, not an independent human or professional philological audit. Independent data sources and automatic checks were used; no claim of zero semantic errors.

## Pinned inputs and verified candidate

- Source: eBible spaRV1909, original 1909 Castellano Reina-Valera, Public Domain per https://ebible.org/spaRV1909/copyright.htm (files dated 2015-08-10; no additional restrictions stated; not a jurisdiction-specific legal opinion).
- CI run [50001261139](https://github.com/elfifo4/bible-translations/actions/runs/50001261139), commit `031160eff8422ee644e802c8a7b2e52934f24909`, candidate [artifact 17092190145](https://github.com/elfifo4/bible-translations/actions/runs/50001261139/artifacts/17092190145). 49 unit tests and full builds succeeded.
- Source archive, package, mapping audit and Hebrew reference SHA-256 pinned in config/rv1909-release.json. Recomputed first three from downloaded artifact; each matches CI.
- 23,202 unique target IDs, exact set equality with all 929 actual app chapter assets extracted locally from artifact 11512419950. The corresponding 929 Git blobs at pinned original app revision 6ba3df43b739e87a5250e4af3bd84408d719722d and PR #762 head 0b32dc0e7fe1144448d4d06dd2c7069516f08f95 match. No private text published.
- Exact reconstruction of all 23,129 nonempty source markers, 16 documented empty markers, three source-only variants (JOS 21:36–37 and NEH 7:68 in source numbering, absent as content in app inventory; independently checked locally). No missing/duplicate target IDs. 20,919 identity, 1,914 number bridge, 351 overrides, 18 joins. 300 generated source-specific overrides, 2,217 audit change records. Compressed 1,264,035 bytes; expanded 5,910,144 bytes; longest verse 448 UTF-16 units. No v2 fields.
- Whole-corpus Strong audit: 23,201 compared, 23,150 not flagged, 51 flagged, 1 without evidence. 18,822 parity-matched and 4,379 fallback rows. These are screening metrics, not a measured semantic accuracy. All 52 whole-verse flags and final adjacent-boundary flag were rechecked against actual app Hebrew. Decisions are in release config. All final flags are comparison limitations, not known misalignments. Residual risk remains in unflagged mappings.
- Earlier diagnostics corrected Psalm 56 title, JDG 14:18–20, 1CH 1:30–32, 1CH 21:4–5 and 15–30, plus eight adjacent-clause transfers. Rechecked these eight transfers against actual app Hebrew on the final downloaded artifact. Source text preserved exactly after USFM markup/whitespace normalization.
- Portuguese dry run: 39 books, 23,145 source rows, 23,184 provisional target mappings, 18 missing, 20 issues, 4 unused superscriptions. Not published. Skill entry files and workflow tested; actual Claude/Codex agent auto-discovery not exercised.
- Native Android/iOS installation not performed. App phase 1 PR #762 was open at last check. Schema-1 dynamic discovery, language es, LTR, sizes and field bounds are compatible by code review; feature flag must be enabled in an app build containing phase 1.

## Release decision

Approve only the exact v1 bytes and audit hash in config/rv1909-release.json, contingent on CI's actual staging gate passing and standard branch merge checks. Publish through existing Pages workflow, verify live exact manifest and all three package digests and ID sets. No source archive, diagnostic artifact, private data or v2 output in Pages. No app, Remote Config or Bible-RAG changes.

## v2 deferred

18,744 proposals (18,717 Strong), zero approved or game-eligible. Existing partition quality gates remain unchanged; independent semantic review and platform tests are required. Do not infer v2 readiness from this v1 approval.
