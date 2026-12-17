# Handover — 2026-12-16

## CURRENT STATUS — 2026-12-16: all three requested steps COMPLETE

Both approved English editions are publicly available in [the production catalog](https://elfifo4.github.io/bible-translations/manifest.json). The shared deployment [run 49882905211](https://github.com/elfifo4/bible-translations/actions/runs/49882905211) completed successfully; live HTTPS downloads, SHA-256, compressed sizes, decompression and 23,202 unique target verse IDs per edition were verified. No outstanding blocker for this release. The historical checkpoints below are retained for auditability and superseded by this status.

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

## JPS + BSB release task — 2026-12-16
User authorized full app inventory verification (read-only), JPS publication, BSB Old Testament import, then shared catalog publication. Work on `work/jps-bsb-catalog`. Preserve release gates and immutable JPS bytes. Step 1 in progress; steps 2–3 pending. No app changes. Check Pages access and workflow dispatch capability before claiming publication.

### Step 1 checkpoint
Pinned private app master commit 6ba3df43b739e87a5250e4af3bd84408d719722d, directory shared/src/commonMain/moko-resources/assets/allChapters: all 929 filenames listed. Six additional files read by exact SHA and verse endings counted (1 Kings chapters 1–6: 53, 46, 28, 20, 32, 38). Full file-content audit remains incomplete: connector returns no bulk archive; 30-file batch hit per-call limit; container cannot resolve external DNS. Do not flip appReferenceReviewed. Pages settings and workflow dispatch are not exposed by connected GitHub actions. No production publication verified.
### Step 2 checkpoint
BSB selected from eBible engbsb USFM, https://ebible.org/bible/details.php?id=engbsb (source files dated 2026-12-07) and publisher https://berean.bible/licensing.htm (public domain since 2023-04-30). Import OT only. Preserve exact verse text, separate source refs, flag non-trivial splits and superscriptions for human review. Candidate mapping based on JPS English-numbered references is provisional, not evidence of equivalent BSB verse divisions. No BSB release before real archive, complete coverage and independent review.

### Step 2 implementation checkpoint
Added scripts/build_bsb.py, config/bsb-overrides.json, config/bsb-release.json, tests/test_bsb.py, NOTICE.md update and CI candidate build. BSB parser filters canon to 39 OT books; stores upstream rows and Psalm superscriptions; uses JPS only as a provisional numbering bridge; blocks unreviewed splits/joins, conflicts and variants. No JPS payload code changed. Real BSB run required; approval config intentionally false/null. Six new synthetic tests, pending CI result.
### Step 3 implementation checkpoint
Manual publish workflow now accepts include_bsb (default false). JPS-only release gate unchanged; shared catalog appended only when BSB passes audit and explicitly reviewed pinned hashes. Candidate metadata and source rows removed before deployment. No public deployment yet. Do not publish incomplete candidates or commit generated payloads to Git.

### Full verification completed (supersedes earlier blockers)
- App master pinned at 6ba3df43b739e87a5250e4af3bd84408d719722d. All 929 chapter filenames and Git blob hashes also match app installer commit b25befbfa2c160738ceac6a81c412eed2207fd22.
- Downloaded existing Windows installer artifact 11512419950; extracted MSI CFB cabinet stream, MSZIP blocks and application JAR containing 929 assets/allChapters files, without modifying the app. Independently computed Git blob hashes for the extracted original bytes. SHA-256 of sorted filename TAB blob SHA-1 LF rows matches pinned app listing exactly: 8f4cdf098fcc56b50074eb566eb62faae03e817875c65c01127c1772d63a2143. All 929 have UTF-16 BOM; fixed the verification script accordingly. No private text or installer included in this public repo.
- Directly counted Hebrew verse endings across all 929 original assets: 23,202. Compared both downloaded reviewed payloads from CI run 49881065300 (artifact 17039575108): both have 23,202 IDs, 0 missing, 0 extra, 0 duplicates, 0 empty. See docs/app-inventory-review.json. JPS size/hash unchanged. BSB compressed size 1,241,350; uncompressed 5,880,570; source SHA-256 6afa872ce853160e8ef3b7c8f7a18fcaf37ee1de97ec1dd1fab272275e860564; package SHA-256 4cbb02838a53b6e77a7b9fb1551f419bf9240f3b6cee12feba3286815601cc2b. 3 source-only textual variants per edition retained. BSB 23,145 source verses, all 23,202 mapped, zero issues and unused headings. Reviewed all exceptional splits/joins against aligned JPS and direct Hebrew assets (including Psalm 51/52/54/60 titles, 1 Samuel 20/21, 1 Kings 22, 1 Chronicles 12, Exodus 20, Deuteronomy 5, Joshua 21, Nehemiah 7, Psalm 13 and Isaiah 63/64). Coverage is structural, not independent semantic proof of each verse.
- 23 unit tests passed; added further exact source-inventory and BSB anchor checks, latest CI still to check. JPS appReferenceReviewed now true; BSB release flag still false to honor requested order of publishing JPS first. GitHub repository metadata has_pages=true. Since connector has no workflow dispatch action, explicit approved config merge on main triggers existing gated Pages workflow; manual dispatch remains available. After successful deploy workflow checks live HTTPS manifest, sizes, SHA-256, decompression, and verse IDs. Next: merge approved JPS PR, confirm live JPS, then separately approve BSB hashes and publish both. Never set BSB approval before JPS publication succeeds.

### Publication checkpoint
PR #5 merged as 9e43a3e4f9ebade6ad807599fc0b978492294eb1. Main publish run 49882128920 passed unit tests, JPS release gate, configure-pages and artifact upload (17039875197, 1,246,401 bytes); deploy-pages failed to discover freshly uploaded artifact. Artifact is visible via REST; requested rerun of failed job. No live JPS verified yet. Branch work/approve-bsb-v1 created for later BSB approval; do not approve BSB until JPS public verification succeeds.

- Rerun of 49882128920 failed because two artifacts share the name github-pages, consistent with actions/deploy-pages issue #451. Fix: unique run/attempt artifact names, actions:read and wait for artifact metadata to appear before deploy. Explicit publicationAttempt=3 config change triggers fresh run on main. BSB remains unapproved until JPS live verification.

## 2026-12-16 — JPS production verified; BSB release approved

- Step 1 COMPLETE: JPS v1 publicly deployed and verified by [run 49882557768](https://github.com/elfifo4/bible-translations/actions/runs/49882557768). Live catalog and gzip payload matched the reviewed SHA-256, 1,243,599 bytes, and 23,202 target verses. Unique artifact naming plus API visibility polling fixed the Pages deployment race.
- Step 2 COMPLETE: BSB v1 import, direct app inventory verification, mapping review and all release checks completed. Reviewed source SHA-256 `6afa872ce853160e8ef3b7c8f7a18fcaf37ee1de97ec1dd1fab272275e860564`; payload `4cbb02838a53b6e77a7b9fb1551f419bf9240f3b6cee12feba3286815601cc2b`.
- Step 3 IN PROGRESS: BSB release configuration approved only after successful live JPS verification. Merge this branch to main; then inspect the triggered Publish reviewed editions run. Do not mark complete until the public verifier confirms both editions and their hashes. No changes to the application or Bible-RAG.

## Final release checkpoint — 2026-12-16 19:20 UTC

- Step 1 COMPLETE: JPS v1 published first and verified (run 49882557768).
- Step 2 COMPLETE: BSB OT v1 imported, mapping reviewed, full app inventory checked and hashes approved.
- Step 3 COMPLETE: PR #7 merged as `adb7e9b2e792af4020f714276dac989f3c01f47c`; [shared production deployment](https://github.com/elfifo4/bible-translations/actions/runs/49882905211) passed all 23 unit tests, both release gates, deployment and public verification. JPS: 1,243,599 bytes, SHA-256 `a120f6f2d17af9eef9356f13c59ee2737b3e88782f47a1f50cb4b5a7d00a4f29`. BSB: 1,241,350 bytes, SHA-256 `4cbb02838a53b6e77a7b9fb1551f419bf9240f3b6cee12feba3286815601cc2b`. Both 23,202 verses. All 929 app files independently verified. Structural coverage is not a semantic review of every verse.
- Public paths: `manifest.json`, `jps1917/v1/tanakh.json.gz`, `bsb/v1/tanakh.json.gz` relative to https://elfifo4.github.io/bible-translations/.
- Next separate task: integrate catalog/download/cache in the app and implement bilingual reading. No app or Bible-RAG code changed. Preserve immutable edition-version payloads; future text or mapping changes require new version numbers.

## Partition task checkpoint (2026-12-16)
Branch work/verse-partitioning-v2 from 20a96e308125295e8cc2541bfda709ed9c8512e0. Read AGENTS, README, HANDOVER, FORMAT, build and publication workflow, source notices; inspected reference app code and call sites at pinned commit. Actual priorities differ from initial description (see docs/PARTITION_ALGORITHM.md). Direct HTTPS/catalog and local git failed DNS; prior successful production verifier recorded above, fresh CI verification needed. No changes outside this repository. Initial app integration/prompt and contract prepared. Next: implement candidate-only Hebrew extraction/parity checks, English proposal/override pipeline, structural tests, reports and local viewer. No v2 approval, no publication. No semantic review yet.

### Candidate implementation checkpoint
Implemented independent Hebrew reference behavior, licensed WLC cross-check, conservative per-edition corpus lexical ranking, UTF-16 validator, immutable v1 checks, reviewed-override-only enrichment, candidate report, JSON Schemas and synthetic tests. No automatic proposal promoted. No app accent parity yet, no semantic sample, no approved override, no release. Next: run real corpus CI, fix failures, add viewer and inspect quality report. Candidate directory must stay outside Pages build.

### Viewer and CI checkpoint
Added local RTL/LTR viewer, filtering, colored licensed Hebrew/English segments, candidate scores, override export, and CI steps to rebuild and verify v1, then generate separate v2 candidates. CI may fail if source hashes change; do not bypass. Next check actual run logs and artifact, review candidate stats, verify direct app accent parity offline using original assets, conduct stratified semantic review, only then design release gate/manifest update. Current v2 not approved; no Pages workflow or production config changed.

### First full candidate results (run 49890193395; PR #9)
37 tests passed; both original v1 release gates and fresh live HTTPS verification succeeded (JPS 1,243,599 bytes, BSB 1,241,350 bytes, exact pinned digests). Both candidate v2 packages contain all 23,202 rows; no v1 text or mapping changes. Hebrew counts 22,836 two-part, 366 three-part, zero unsplit/exception in this run; selected accents atnachta 21,567, tarcha 789, zaqef qaton 602, ole/yored 418, ravia 184, paseq 8 (counts overlap for three parts). Strict WLC parity 4,957. JPS proposals 4,440, BSB 4,258; all 23,202 rows in each unresolved, zero approved; not ready. Artifact 17041986928.
Local direct app check: downloaded existing private installer artifact 11512419950 into local runtime, extracted 929 chapter assets, verified sorted blob hash list SHA-256 8f4cdf098fcc56b50074eb566eb62faae03e817875c65c01127c1772d63a2143 matches app commit 6ba3df43b739e87a5250e4af3bd84408d719722d. Ran JVM Kotlin harness transcribed from inspected reference algorithm and default random-verse preprocessing on all original assets, no changes/uploads to app or private content. Compared all 23,202 IDs and part counts: 23,202 match; all 4,957 strict WLC-matched rows also match consonantal segment boundaries. This is a JVM reference harness with reconstructed preprocessing, not an Android/iOS/Web app runtime test. Revised source comparison uses independent divider selection and consonantal boundary match, not exact vocalization; separate counts retained. Need rerun and compare expanded parity; add a reproducible local comparison tool, review real samples, and keep release blocked.

### Expanded real-corpus run and diagnostic review
Run 49891103387 succeeded, artifact 17043366095. Hebrew: 18,822 matched WLC segment boundaries (4,909 exact text), 12 differing boundaries, 4,368 unmatched or ambiguous consonantal references. Local JVM reference harness confirmed 23,202/23,202 app part counts and all 18,822 matched segment boundaries. Not a four-platform runtime test. JPS 18,227 proposals, BSB 17,914. Both candidate payloads structurally valid, all text unchanged. A 29-reference/58-row model-assisted diagnostic review (not independent) identified substantial errors. Added globally hash-pinned fixture with 29 JPS and 26 BSB individually selected provisional offsets, 3 BSB non-contiguous unresolved. Medium only, zero high/game-eligible. Candidate-only catalog and viewer included in build. No paid API, no app/RAG changes, no production modifications. Next: check latest CI, then independently review/calibrate, resolve source differences, test Android/iOS/JS runtime and implement gated v2 publication only after passing. PR #9 remains draft.

### Latest verified checkpoint — 2026-12-16
- Implementation commit f83e200b8795f827da85f958b71b18b6f6fc8955; [CI run 49892598319](https://github.com/elfifo4/bible-translations/actions/runs/49892598319) completed SUCCESS: 40 unit tests, immutable JPS/BSB v1 release builds, fresh HTTPS v1 verification, candidate build and both artifact uploads. [Candidate artifact 17044540207](https://github.com/elfifo4/bible-translations/actions/runs/49892598319/artifacts/17044540207) downloaded and checked locally; contains viewer.html, review.json, report.json, candidate-manifest.json and both v2 gzips. SHA-256 and decompression independently verified. Viewer JavaScript passed node --check; browser UI interaction not exercised.
- JPS v2 candidate: 23,202 verses, 29 medium/model_review, 23,173 unresolved, 18,227 algorithm proposals, 0 high/game eligible; gzip 1,288,090 bytes, uncompressed 7,701,125, SHA-256 d5fb1a3e4acd09fbb1e18da311e53841a0c095f1eb25d68950233a72e77cb38b.
- BSB v2 candidate: 23,202 verses, 26 medium/model_review, 23,176 unresolved, 17,914 proposals, 0 high/game eligible; gzip 1,286,182 bytes, uncompressed 7,483,547, SHA-256 cdfad922d4442a1bfde9850f022ca0da2fbc3b526a54d9100856eb818503efa7.
- Review outcomes (29 per edition): JPS 18 exact proposals, 9 different, 2 missing; BSB 15 exact, 8 different, 3 missing, 3 non-contiguous. Diagnostic model review, not independent; no accuracy extrapolation. Local Node.js and Kotlin/JVM substring checks passed all 55 model-reviewed rows and supplementary-character synthetic case. Android/iOS and browser UI not tested.
- No v2 Pages publication, no approval config changes, no merge. Production catalog still v1 verified. Phase 1 app work can start using APP_INTEGRATION and CLAUDE_APP_IMPLEMENTATION_PROMPT on branch. Exact next step: independently review the diagnostic fixture and larger stratified sample; improve alignment model on a separate development set; resolve 4,380 WLC source discrepancies and verify platform runtime equivalence; then implement and test actual v2 release gates/compatibility and publish only with approved hash. Never copy private app assets or source to this public repo.

### Feature flag requirement (2026-12-16)
User requested the complete translation feature behind a flag. Updated app prompt and integration contract: master `feature_flag_bible_translations`, default false; proposed subordinate `feature_flag_bible_translation_partitions`, default false, effective only when master and approved edition capability are true. No app or Remote Config changes. Phase 1 remains independently implementable. Gate UI, navigation, network and background work; preserve verified local data when disabled. Tests required in app PR.


### Spanish edition and reusable skill — task prompt (2026-12-17)
PR #9 is merged into main (9ac817d8bc7b579ed0d7b5c8712b3a521b283b82); #3 and #4 were closed as superseded. The v2 partition candidate remains unpublished; v1 English production configs are unchanged. The owner reports app phase 1 implemented by Claude; verify current app code read-only in the next task. Combined future implementation prompt: [ADD_SPANISH_TRANSLATION_AND_SKILL.md](docs/prompts/ADD_SPANISH_TRANSLATION_AND_SKILL.md), including all 18 sections, RV1909 import, semantic partitions, guarded release and reusable add-bible-translation Skill. This checkpoint only stores the prompt; no Spanish import, Skill implementation or release has begun. Next: execute the prompt when the owner invokes it in a new session, using a fresh task branch off current main.


## 2026-12-17 — RV1909 + reusable skill (in progress)
- Task branch `work/rv1909-and-skill` created from main; all 18 prompt sections read. Plan and self-review: docs/RV1909_PLAN.md.
- eBible source identifies RV1909 as Public Domain, Castellano 1909, last updated 2013-12-13. Archive SHA not yet measured. Local clone failed DNS; use existing CI candidate workflow.
- App phase 1 PR #762 open, head 0b32dc0e7fe1144448d4d06dd2c7069516f08f95. English v1 immutable, v2 research only. No changes outside repo. Next: implement candidate importer, language profile, viewer and skill; run real CI and review mapping.

### Implementation checkpoint
- Added generic candidate USFM importer, RV1909 config, source-bound overrides (empty pending evidence), Spanish lexical profile, full-corpus partition candidate runner (requires complete mapping), dynamic viewer, synthetic tests, shared skill and CI integration. No production publication code or approval changed. See docs/RV1909_SOURCE_AND_APP.md.
- Next: inspect CI run, actual source inventory and audit; fix parser and mappings with Spanish/Hebrew evidence, independently validate; only then approve v1 and consider gated publication. If mappings incomplete, partition runner explicitly abstains. No tests claimed before CI.

### RV1909 source diagnostics — 2026-12-17
CI 49994244910: 44 unit tests, both English v1 builds and live digest verification, English partition candidates all passed. Spanish import failed at empty NUM.12.16. Downloaded original archive (artifact 17087644112), SHA-256 25da82e20aafba5a1c4e7bc3ab4805e098a72fcbe2ded4c05dc17539c9e7dfc1. Actual source has 23,145 markers, 16 empty markers, embedded Psalm titles, Strong annotations. Added strict pinned Spanish parser and provisional source-specific shifts/splits/joins; independent mapping review still required. No publication approval. Next: execute full build, inspect audit and correct failures; evaluate Strong-based alignment against licensed Hebrew.
