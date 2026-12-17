# App integration — production v1; partition v2 candidate contract

Production catalog: https://elfifo4.github.io/bible-translations/manifest.json
The only hard-coded network endpoint is this HTTPS catalog. The live v1 schema is documented in FORMAT.md. At this checkpoint v2 is NOT approved or available. Do not guess download URLs.

## Phase 1 (independent of partition research)
Decode catalog schemaVersion=1 and editions[]; each entry uses id, name, language (BCP47), canon, version, license, source, sourceSha256, referenceSha256, downloadPath, format, sizeBytes, uncompressedSizeBytes, sha256, verseCount, chapterCount, versification. Filter supported canon/format/schema; legacy entries without per-edition schemaVersion mean 1. Unknown fields should be ignored; reject unknown required schema, duplicate IDs/versions and unsafe relative paths (no traversal, scheme, authority, redirects outside the origin/path prefix). Catalog source and reference hashes are provenance, not download hashes. The catalog is trusted via HTTPS; hashes detect corruption, not compromised hosting.

Download only on user confirmation; show compressed size and available local storage. Stream into a temporary file/blob with cancellation and byte cap equal to sizeBytes (also impose an app hard cap); verify SHA-256 of compressed bytes, exact size, decompress gzip with a streaming output cap equal to uncompressedSizeBytes and a hard cap, verify exact output size. Reject malformed JSON, wrong schema/edition/version/versification, duplicate/missing IDs, invalid book/chapter/verse or empty text. Validate against the app's Hebrew inventory, not ordinal source refs. Never install a partial edition. Use a transaction or atomic rename of a verified versioned store and active pointer; retain last good version on error, cancellation or update. Cleanup temps on startup. No server/auth/Firebase Storage.

Use commonMain models, repository, use cases, update policy and state. Platform adapters for streaming HTTP, gzip, SHA-256, storage; reuse existing project abstractions where possible. Android/iOS/Desktop: versioned SQLite or indexed local files in application storage, transaction keyed by (edition,version,book,chapter,verse), chapter query, avoid holding all editions in RAM. Web: IndexedDB, transactional active pointer, quota/eviction handling, gzip DecompressionStream or tested fallback; no dependency on service-worker HTTP cache for durability. Verify actual downloaded bytes, not transparent HTTP decompression. Offline reads after installation. Hebrew remains independent and always available.

Manage editions: download state/progress/cancel/retry, installed version, actual stored bytes, manual update/delete, optional auto-update (respect connectivity/preferences), multiple installed editions. Check catalog at most once per 24h during normal use; explicitly revalidate when opening management screen (deduplicate concurrent fetches); cache last successful catalog offline. On deletion atomically clear active pointer and switch to Hebrew if active; retain independent bookmarks/study state; clear temp/cache files. Updates never remove working version before verified replacement. Handle unknown schema without breaking existing installs.

Bilingual chapter view: Hebrew right RTL, translation left LTR for English, one row per Hebrew verse ID; adapt mobile width with wrapping or stacked option. Use full text unchanged; sourceRef/sourceRefs are source numbering only. sourceOnly is separate, never misassigned. Missing translation shows a fallback without blocking Hebrew. Languages must be data-driven.

## Phase 2 (only after approved partition capability)
Candidate payload schemaVersion=2, edition version=2, partitionAlgorithmVersion and partitionSource metadata. Per-row splitOffsets (UTF-16, zero-based, at whitespace after the preceding segment), partitionStatus, optional partitionConfidence and partitionMethod; Hebrew part count is 1/2/3 when known. See FORMAT.md and schema. Never use v1 or unresolved/not_applicable for split games. Only aligned/high is eligible initially; validate offsets and preserve exact text. Use 2 or 3 parts; choose randomly by eligible ID; for unsplit reading never modify text. Progressive exposure falls back to full verse, never skips a verse. For bilingual matching verify Hebrew partition parity with the pinned reference; current app's separate legacy half-verse behavior is not the authority.

Kotlin commonMain example (extend existing payload/row models; preserve mapping):
```kotlin
@kotlinx.serialization.Serializable
data class TranslationVerse(
    val book: String, val chapter: Int, val verse: Int, val text: String,
    val sourceRef: String, val sourceRefs: List<String>, val mappingMethod: String,
    val splitOffsets: List<Int> = emptyList(),
    val partitionStatus: String? = null,
    val partitionConfidence: String? = null,
    val partitionMethod: String? = null,
    val hebrewPartCount: Int? = null,
)
fun splitVerse(text: String, offsets: List<Int>): List<String> {
    require(offsets.size <= 2 && offsets.zipWithNext().all { (a,b) -> a < b })
    require(offsets.all { it in 1 until text.length && text[it] == ' ' &&
        !(text[it-1].isHighSurrogate() && text[it].isLowSurrogate()) })
    val boundaries = listOf(0) + offsets + listOf(text.length)
    return boundaries.zipWithNext { a,b -> text.substring(a,b) }.also {
        require(it.all { part -> part.any { c -> c.isLetterOrDigit() } })
        require(it.joinToString("") == text)
    }
}
```
The publisher enforces stronger grapheme/boundary validation; client must reject malformed metadata and fall back to full text, not silently repair offsets. Trim only at rendering time. JSON ignoreUnknownKeys=true; test known/unknown statuses, schema, Unicode supplementary chars, combining marks, cancellation, corrupt gzip and offline upgrade on Android, iOS, JVM Desktop, JS/Web. UTF-16 contract is chosen for Kotlin/JS substring; actual four-target runtime tests are pending and are a release/integration requirement, not claimed complete.

## Catalog compatibility plan
Keep root schemaVersion=1 and existing editions entries pointing at immutable v1 until v2 is approved; optional root versions[] lists additional full edition descriptors (including schemaVersion, supportsPartitioning, partitionAlgorithmVersion, partitionCoverage). New clients group by id and choose highest supported version; v1 fallback remains. Check existing clients tolerate additive root fields before publishing. No production catalog change in this task checkpoint.

## Real reviewed candidate examples (not live, medium/model_review)
GEN 1:1 JPS and BSB [28]; GEN 1:4 JPS [40], BSB [36]; PSA 101:3 JPS [42,78], BSB [45,85]. Psalm 101:7 BSB remains unresolved because negation scope cannot be faithfully represented by the same continuous parts. Do not use these examples in games. A candidate manifest is generated only within the separate artifact; it is not the production endpoint.

## Mandatory feature flags (all supported platforms)

Use the application's existing feature-flag abstraction and Remote Config integration, including the existing platform fallbacks. Register `feature_flag_bible_translations` (master gate, default false). Reserve `feature_flag_bible_translation_partitions` (phase 2, default false); effective partition access is master AND partition flag AND an installed approved edition with partition capability. Never activate either remotely or change unrelated flags as part of implementation.

When the master gate is false or no valid flag value has been obtained, keep all translation UI and entry points hidden (including settings, edition management, bilingual display controls, menus and deep links); guard navigation and use cases as well as UI. Do not fetch the catalog, perform background update checks, start downloads or activate previously downloaded translations. If the gate switches off during use, cancel in-flight translation work safely, clean incomplete temporary files, close translation-only screens or return to Hebrew-only display, and retain installed verified editions, bookmarks and preferences for re-enable. No destructive deletion solely due to disabling the flag. Hebrew study and existing games must remain unaffected. Follow the existing project's policy for cached Remote Config values and offline access; do not add a parallel flag service. Do not treat flags as an authorization/security boundary.

Phase 1 must function with master=true and partition=false. Partition-only surfaces and logic remain unavailable until phase 2 is implemented and approved; a true secondary flag cannot override a false master flag. Add common tests for all four flag combinations, default/offline/unknown values, remote disable during download and bilingual reading, re-enable with installed data, direct navigation, and no translation network traffic while disabled. Verify behavior on Android, iOS, Web and Desktop and document any platform-specific limitations. Do not hardcode an enabled value for production or tests outside injected test providers.
