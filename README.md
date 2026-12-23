# Bible Translations

Versioned, downloadable Tanakh editions for bilingual reading, offline use and Bible study. Independent data repository for the First in the Bible Quiz app (הראשון בחידון).

## Status

**Reviewed v1 editions:** JPS Tanakh 1917, Berean Standard Bible, Spanish Reina-Valera 1909, Portuguese Bíblia Desbloqueada Literal, and French Louis Segond 1910. See the live manifest for deployed versions. Each maps to the same 23,202 Hebrew verse IDs across 929 chapters. BDL is CC BY-SA 4.0; the other four are public domain per eBible.org. No Mechon Mamre content is used. Further languages are planned.

## Build locally (Python 3.11+, standard library only)

    python -m unittest discover -s tests -v
    python scripts/build.py
    python scripts/build_bsb.py

The build downloads the original USFM ZIP a versioned Open Scriptures Hebrew Bible reference archive and the pinned Bible-RAG reference corpus, caches both in .cache/, and writes a candidate into build/. Offline: supply --jps-zip and --reference-zip and --app-reference pointing to downloaded inputs. See --help.

The output includes source SHA-256, source references, Hebrew mapping, a coverage audit, deterministic compressed JSON and a candidate manifest. No original Hebrew text or morphological data is redistributed. The app's related Bible-RAG corpus provides target IDs; WLC is an independent comparison. Explicit split markers are resolved and known differences are documented. All 39 book IDs represent the same 24-book Tanakh canon.

## Consumer contract

See [docs/FORMAT.md](docs/FORMAT.md). Use USFM book IDs and Hebrew chapter/verse IDs, not ordinal book indexes. Download a complete edition on demand; verify SHA-256 and compressed size before atomic installation. Keep the existing Hebrew corpus as the app's source of truth. Do not display an unmatched verse as a different verse.

## Publication

CI runs unit tests and attempts a real-data build, retaining a candidate artifact. Review the report and compare with the app's Hebrew corpus before approving a release. Source, WLC reference, Bible-RAG reference and generated package hashes are recorded in config/release.json. The first candidate passed structural checks against all 23,202 Bible-RAG references and against every actual app chapter. Pages deployment is triggered by explicit approved-config changes merged to main, or manual dispatch. Unapproved candidates cannot publish.

Verified production endpoint: https://elfifo4.github.io/bible-translations/manifest.json

## Licensing

Original repository code: MIT. JPS 1917 and BSB: public domain per source. See [NOTICE.md](NOTICE.md) for separate source notices and limitations. Future editions require individual license review.

## Roadmap

- Completed: JPS v1, BSB OT v1 and RV1909 v1 import, audit and publication.
- Next: integrate catalog and edition downloads into the app.
- Add more languages as needed without changing the consumer schema.

See [HANDOVER.md](HANDOVER.md) for operational status and blockers.

## JPS v1 initial verification

17 unit tests passed, all 11 targeted anchors passed, 23,145 source verses, 23,202 aligned Hebrew references, zero missing/extra/collisions. Three source-only textual variants retained. Compressed package: 1,243,599 bytes. [CI run and artifact](https://github.com/elfifo4/bible-translations/actions/runs/49781848135). Artifacts expire; regenerate with the pinned inputs.

The full Bible-RAG reference and actual app inventory (all 929 original chapter assets, matching pinned Git blob hashes) were independently checked read-only for both candidates. See [app inventory review](docs/app-inventory-review.json). To repeat the direct local check, run:

    python scripts/build.py
    python scripts/verify_app_inventory.py --assets /path/to/allChapters --package build/jps1917/v1/tanakh.json.gz

The full direct app check succeeded. Both approvals are recorded and the [shared production deployment](https://github.com/elfifo4/bible-translations/actions/runs/49882905211) verified both live packages. To build BSB candidate after building JPS, run `python scripts/build_bsb.py`. Both editions use the same schema and target references; source identifiers are edition-specific.

## Verse partition research (unreleased)
See [design](docs/VERSE_PARTITIONING.md), [reference behavior](docs/PARTITION_ALGORITHM.md), [validation](docs/PARTITION_VALIDATION.md), [app integration](docs/APP_INTEGRATION.md) and [Claude prompt](docs/CLAUDE_APP_IMPLEMENTATION_PROMPT.md). Production remains v1.

Candidate-only build: run approved v1 builders, then `python scripts/build_partitions.py`. Output is partition-candidate/, never the Pages build directory. Open viewer/index.html locally, load partition-candidate/review.json (or download the CI artifact), filter and review. Serve via `python -m http.server 8000` from repo root for secure-context digest support. Export overrides, merge with existing config/partition-overrides.json (do not discard earlier approvals), independently review and rerun. No generated corpus committed.

## Partition research checkpoint
Unpublished candidates and local review viewer: [successful full build 49892598319](https://github.com/elfifo4/bible-translations/actions/runs/49892598319), artifact `partition-candidates-and-review`. Extract, open viewer.html and select review.json. See HANDOVER for quality blockers. Do not use candidate URLs or game metadata in production. Phase 1 app integration can use live v1 now.

## Spanish RV1909 v1
[Release review](docs/RV1909_V1_REVIEW.md) and hash-bound approval in config/rv1909-release.json. Build with `python scripts/build_edition.py` after the English v1 builders; validate with `python scripts/release_rv1909.py`. Stage only after approval using `--stage`. [Verified deployment 50002451918](https://github.com/elfifo4/bible-translations/actions/runs/50002451918), 2026-12-17. [Download Spanish v1](https://elfifo4.github.io/bible-translations/rv1909/v1/tanakh.json.gz). Spanish v2 stays unpublished. Reusable [add-bible-translation skill](.agents/skills/add-bible-translation/SKILL.md).

## Brazilian Portuguese BDL v1
Bíblia Desbloqueada Literal 6.10, language `pt-BR`, CC BY-SA 4.0. The [release review](docs/BDL_V1_REVIEW.md) and `config/bdl-release.json` pin the exact source, package, both alignment audits and full attribution notice. After staging JPS, BSB and RV1909, run `python scripts/release_bdl.py --stage`. Publication is gated by CI and the Pages deployment's live verification. Once deployed, the catalog advertises `bdl/v1/tanakh.json.gz` and the versioned public notice is `bdl/v1/credits.txt`. No partition offsets in v1.

## French LSG 1910 v1

See [full French release review](docs/LSG1910_V1_REVIEW.md). Rebuild and audit using `python scripts/release_lsg1910.py`; `--stage` includes the hash-approved package in the catalog after the other four v1 editions.
