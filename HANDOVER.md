# Handover — 2026-12-16

## Scope and decisions
Only elfifo4/bible-translations. Start with JPS 1917 from eBible, on-demand whole-edition downloads; BSB later. MIT for original code; separate source notices. Source verse identifiers remain traceable. Hebrew WLC inventory is an independent check; the app's existing Hebrew corpus remains authoritative.

## Work in this branch
README, license/notice, schema docs, importer and tests, review config, CI candidate artifact and manual Pages workflow. No app or other repo changes.

## Verification status / blockers
- eBible source license and public download URL checked. eBible Joel 3:1 explicitly displays Hebrew 4:1; source numbering is NOT globally identical.
- Direct archive retrieval in assistant container failed (DNS/network unavailable). Full real-source parsing and alignment not yet verified locally. CI is intended to download archives and report actual results; synthetic tests alone are not proof.
- Release approval hashes are deliberately unset. No public production manifest or edition is claimed.
- Pages settings require owner/admin configuration if not already enabled. Connector does not provide a Pages configuration action.
- The exact app Hebrew inventory has not been compared. Do not turn on release approval before this.

## Next steps
1. Inspect CI run and candidate artifact; if parsing fails, inspect original USFM marker forms and add regression tests.
2. Review audit missing/extra/collision/alternate mappings and any textual gaps; add only verified overrides with reasons. Compare all target references to the app corpus; document exceptional merged/split verses and confirm anchors (Joel, Malachi, Psalms).
3. After independent review set source/reference/package SHA-256 and appReferenceReviewed in config/release.json. Preserve immutable v1 bytes; bump version for changes. Run unit/integration validation.
4. Enable Pages Settings > Pages > Build and deployment > Source > GitHub Actions. Run manual Publish workflow from main. Verify HTTPS manifest, downloaded byte size, digest and decompression from a client.
5. Integrate downloader in app in separate authorized work; later add BSB with its own data license and mapping.

## Real-data run and follow-up (2026-12-16)
CI run 49780838479 passed 10 tests and downloaded both full archives. 23,145 source verses; WLC 23,213; initial mapped 23,137, 77 missing, 1 extra, 8 collisions. Four anchors passed. Candidate compressed size 1,148,885 bytes. Source SHA-256 997d2a09fac576edbb9292c33070249acdcac488e28bf97c3da8d03b80f61d51. Artifact 16988778728. The initial candidate is not suitable for production.

Read-only inspection of pinned Bible-RAG chapter data revealed different verse divisions (Exodus 20:22 verses, Deuteronomy 5:29, Numbers 25:18, Nehemiah 7:72). The next importer version uses this corpus as target, splits inline Hebrew reference markers, joins reviewed commandments/Psalm 13/Isaiah 63 segments, keeps Nehemiah horses/mules as a source-only textual variant, and preserves all source rows in the candidate artifact. These adjustments were checked against relevant Bible-RAG chapter text; the new full-run audit is still required. No changes to Bible-RAG.

## Second real-data run
Run 49781346275 succeeded (13 tests); Bible-RAG reference contains 23,202 verses. Candidate had 3 missing, 4 extra, 1 collision. Audit identified Joshua 21's two source-only verses, Samuel I chapter 23/24 and Jeremiah chapter 30/31 boundaries, a Psalm 42 book heading preceding explicit reference markers, and Psalm 70's missing embedded split marker. Read-only comparison with Bible-RAG confirmed the adjustments implemented in the next commit. Source-only material is not discarded: Joshua 21:36–37 and Nehemiah 7:68 remain in sourceOnly with provenance. Raw upstream archive is retained in the CI artifact for reproducibility. Full-run confirmation pending. No production release yet.

## Validated candidate (final import run)
- Commit a75100962cfb966da0267f62f30ce3e98ed4ed7c; CI run https://github.com/elfifo4/bible-translations/actions/runs/49781848135 (success). The two preceding fixture failures were fixed; 17 unit tests now pass. All 11 anchors passed.
- 23,145 source verses; 23,202 Bible-RAG target IDs; zero missing, extra or collisions; 3 source-only textual variants retained. 929 target chapters, 39 book IDs.
- Candidate artifact 16992160843: original USFM zip, all source rows, audit, candidate manifest, and gzipped payload. Payload 1,243,599 bytes compressed, 6,097,947 uncompressed. Downloaded artifact independently checked for hash, decompression, unique IDs and source count. SHA-256 a120f6f2d17af9eef9356f13c59ee2737b3e88782f47a1f50cb4b5a7d00a4f29.
- Actual app asset directory lists 929 files. Independently counted sof pasuq in the 12 exceptional chapters (Exodus 20, Deuteronomy 5, Numbers 25/26, Joshua 21, I Samuel 23/24, Jeremiah 30/31, Psalms 42/70, Nehemiah 7); every count agrees with Bible-RAG. This is a spot check, not all 929 app files. The complete direct check script is included; appReferenceReviewed remains false.
- Pin observed hashes in config/release.json. Production publication still intentionally blocked until direct full inventory check, Pages configuration, and manual publish. Issue #2 tracks these steps. No modifications to app or Bible-RAG.

## Full app inventory approval (2026-12-16)
Owner enabled GitHub Pages with GitHub Actions. No ZIP upload needed: used an existing Windows installer artifact (private app repo, read-only) and extracted all 929 assets from its bundled JAR. Git tree blob IDs in the installer build and current app master were identical for all 929 filenames. Independently computed SHA-256 of sorted filename + TAB + Git blob SHA-1 + LF from both extracted bytes and current Git tree: 8f4cdf098fcc56b50074eb566eb62faae03e817875c65c01127c1772d63a2143. All 929 files are UTF-16 with BOM (5,963,456 bytes); fixed verifier to handle UTF-16/UTF-8. All 23,202 IDs match the pinned JPS package, 0 missing, extra or duplicates. The proof is in docs/validation/jps1917-v1.json; no Hebrew source files or installer are committed or published. This is a structural check, not a full semantic translation review. Approval is now true for this exact candidate. Publication workflow runs on approved config change merged to main and checks the deployed public manifest and compressed package via HTTPS. Next: verify deployment succeeded, close issue #2 only then; app integration is separate work. No changes to the app or Bible-RAG repositories.
