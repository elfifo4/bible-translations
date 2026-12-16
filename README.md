# Bible Translations

Versioned, downloadable Tanakh editions for bilingual reading, offline use and Bible study. Independent data repository for the First in the Bible Quiz app (הראשון בחידון).

## Status

Initial edition: **JPS Tanakh 1917**, English, from [eBible.org](https://ebible.org/Bible/details.php?id=engjps) (public domain). BSB Old Testament has been imported and independently audited; it is not yet advertised as available. Further languages are planned. No Mechon Mamre content is used. The full-source import, Bible-RAG alignment and direct app verification have passed. JPS is approved for publication; BSB approval follows the first successful publication.

## Build locally (Python 3.11+, standard library only)

    python -m unittest discover -s tests -v
    python scripts/build.py

The build downloads the original USFM ZIP a versioned Open Scriptures Hebrew Bible reference archive and the pinned Bible-RAG reference corpus, caches both in .cache/, and writes a candidate into build/. Offline: supply --jps-zip and --reference-zip and --app-reference pointing to downloaded inputs. See --help.

The output includes source SHA-256, source references, Hebrew mapping, a coverage audit, deterministic compressed JSON and a candidate manifest. No original Hebrew text or morphological data is redistributed. The app's related Bible-RAG corpus provides target IDs; WLC is an independent comparison. Explicit split markers are resolved and known differences are documented. All 39 book IDs represent the same 24-book Tanakh canon.

## Consumer contract

See [docs/FORMAT.md](docs/FORMAT.md). Use USFM book IDs and Hebrew chapter/verse IDs, not ordinal book indexes. Download a complete edition on demand; verify SHA-256 and compressed size before atomic installation. Keep the existing Hebrew corpus as the app's source of truth. Do not display an unmatched verse as a different verse.

## Publication

CI runs unit tests and attempts a real-data build, retaining a candidate artifact. Review the report and compare with the app's Hebrew corpus before approving a release. Source, WLC reference, Bible-RAG reference and generated package hashes are recorded in config/release.json. The first candidate passed structural checks against all 23,202 Bible-RAG references and against every actual app chapter. Pages deployment is triggered by explicit approved-config changes merged to main, or manual dispatch. Unapproved candidates cannot publish.

Production endpoint (deployment verification pending): https://elfifo4.github.io/bible-translations/manifest.json

## Licensing

Original repository code: MIT. JPS 1917: public domain per source. See [NOTICE.md](NOTICE.md) for separate source notices and limitations. Future editions require individual license review.

## Roadmap

- Complete real-data import and audit, reconcile Hebrew app references, publish JPS v1.
- Add BSB Old Testament only, with independent mapping and licensing metadata.
- Add more languages as needed without changing the consumer schema.

See [HANDOVER.md](HANDOVER.md) for operational status and blockers.

## JPS v1 candidate verification

17 unit tests passed, all 11 targeted anchors passed, 23,145 source verses, 23,202 aligned Hebrew references, zero missing/extra/collisions. Three source-only textual variants retained. Compressed package: 1,243,599 bytes. [CI run and artifact](https://github.com/elfifo4/bible-translations/actions/runs/49781848135). Artifacts expire; regenerate with the pinned inputs.

The full Bible-RAG reference and actual app inventory (all 929 original chapter assets, matching pinned Git blob hashes) were independently checked read-only for both candidates. See [app inventory review](docs/app-inventory-review.json). To repeat the direct local check, run:

    python scripts/build.py
    python scripts/verify_app_inventory.py --assets /path/to/allChapters --package build/jps1917/v1/tanakh.json.gz

The full direct app check succeeded. JPS approval is recorded; BSB remains gated until the first publication succeeds. To build BSB candidate after building JPS, run `python scripts/build_bsb.py`. Both editions use the same schema and target references; source identifiers are edition-specific.
