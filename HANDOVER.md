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
