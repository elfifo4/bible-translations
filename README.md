# Bible Translations

Versioned, downloadable Tanakh editions for bilingual reading, offline use and Bible study. Independent data repository for the First in the Bible Quiz app (הראשון בחידון).

## Status

Initial edition: **JPS Tanakh 1917**, English, from [eBible.org](https://ebible.org/Bible/details.php?id=engjps) (public domain). BSB and further languages are planned, not advertised as available. No Mechon Mamre content is used. The full-source import and Bible-RAG alignment passed; the production release is gated on direct app verification and Pages activation.

## Build locally (Python 3.11+, standard library only)

    python -m unittest discover -s tests -v
    python scripts/build.py

The build downloads the original USFM ZIP a versioned Open Scriptures Hebrew Bible reference archive and the pinned Bible-RAG reference corpus, caches both in .cache/, and writes a candidate into build/. Offline: supply --jps-zip and --reference-zip and --app-reference pointing to downloaded inputs. See --help.

The output includes source SHA-256, source references, Hebrew mapping, a coverage audit, deterministic compressed JSON and a candidate manifest. No original Hebrew text or morphological data is redistributed. The app's related Bible-RAG corpus provides target IDs; WLC is an independent comparison. Explicit split markers are resolved and known differences are documented. All 39 book IDs represent the same 24-book Tanakh canon.

## Consumer contract

See [docs/FORMAT.md](docs/FORMAT.md). Use USFM book IDs and Hebrew chapter/verse IDs, not ordinal book indexes. Download a complete edition on demand; verify SHA-256 and compressed size before atomic installation. Keep the existing Hebrew corpus as the app's source of truth. Do not display an unmatched verse as a different verse.

## Publication

CI runs unit tests and attempts a real-data build, retaining a candidate artifact. Review the report and compare with the app's Hebrew corpus before approving a release. Source, WLC reference, Bible-RAG reference and generated package hashes are recorded in config/release.json. The first candidate passed structural checks against all 23,202 Bible-RAG references. Run the direct app inventory check below before enabling release approval. Pages deployment is manual via Actions after enabling GitHub Pages with GitHub Actions as its source. No candidate is published automatically.

Expected production endpoint (not yet verified): https://elfifo4.github.io/bible-translations/manifest.json

## Licensing

Original repository code: MIT. JPS 1917: public domain per source. See [NOTICE.md](NOTICE.md) for separate source notices and limitations. Future editions require individual license review.

## Roadmap

- Complete real-data import and audit, reconcile Hebrew app references, publish JPS v1.
- Add BSB Old Testament only, with independent mapping and licensing metadata.
- Add more languages as needed without changing the consumer schema.

See [HANDOVER.md](HANDOVER.md) for operational status and blockers.

## JPS v1 candidate verification

17 unit tests passed, all 11 targeted anchors passed, 23,145 source verses, 23,202 aligned Hebrew references, zero missing/extra/collisions. Three source-only textual variants retained. Compressed package: 1,243,599 bytes. [CI run and artifact](https://github.com/elfifo4/bible-translations/actions/runs/49781848135). Artifacts expire; regenerate with the pinned inputs.

The full Bible-RAG reference inventory is checked. All 929 chapter filenames and 12 exceptional chapters in the current app corpus were independently spot-checked read-only. For the remaining direct full inventory check, run:

    python scripts/build.py
    python scripts/verify_app_inventory.py --assets /path/to/allChapters --package build/jps1917/v1/tanakh.json.gz

Do not set appReferenceReviewed until the full app check succeeds. Pages deployment is a separate owner setting.
