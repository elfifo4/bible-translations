# BDL candidate (not published)

Build using exact pinned source bytes from the [repaired USFX mirror](https://raw.githubusercontent.com/seven1m/open-bibles/3c3298f0e12b14f279c3080851e07745d8403d0a/por-bdl.usfx.xml) and [approved JPS v1 bridge](https://elfifo4.github.io/bible-translations/jps1917/v1/tanakh.json.gz). Independently validate against the pinned Bible-RAG reference listed in config/release.json. The scripts reject mismatched SHA-256 digests.

    python -m unittest discover -s tests -v
    python scripts/build_bdl.py --source por-bdl.usfx.xml --reference jps-v1.gz --out /tmp/bdl-candidate
    python scripts/validate_bdl.py --source por-bdl.usfx.xml --hebrew-reference all_verses.jsonl --candidate /tmp/bdl-candidate

The diagnostic writes original source rows and an unapproved JSON.gz with metadata and attribution audit. Whitespace is normalized by collapsing Unicode whitespace to one ASCII space and trimming. No Unicode normalization or invisible-character deletion is performed. Footnotes are separate ordered fields, interludes retained in text, Psalm superscriptions mapped provisionally and separately preserved. Non-scriptural headings and book/chapter metadata are not verse text. Exact normalized source reconstruction excludes the single separately verified editorial restoration, so original source bytes remain authoritative. No candidate manifest is generated for the application. Never copy diagnostic output into Pages.

## Owner-approved Psalm 49 restoration

The source lacks Psalm 49's biblical superscription (Hebrew PSA.49.1) in all three historical official file revisions and the pinned mirror. The neighboring Psalm 47:1 has identical Hebrew wording, independently verified using the pinned target corpus (also identical at Psalm 85:1). On 2026-12-18 the owner explicitly approved copying the existing BDL Psalm 47 heading, word for word.

Para o regente musical. Salmo dos filhos de Corá.

The candidate stores donor source reference PSA.47.1, method editorialParallelRestoration and explicit provenance at the row and payload level. Original source PSA.49.1 remains mapped to Hebrew PSA.49.2, unchanged. The original source heading dictionary is unchanged. Reconstruction of all 23,145 genuine source rows continues to pass. A byte-identical repeat build and exact comparison with the preceding candidate confirm that the new row is the only addition or modification to the verse table. No fresh Portuguese translation was generated.

## Verified results

- 23,202/23,202 Hebrew target IDs, 929 chapters, 39 source book IDs.
- 23,145/23,145 original source rows reconstructed, 3 source-only variants preserved.
- 1 explicitly authorized editorial restoration. Zero remaining missing target IDs or parser mapping issues.
- Candidate 1,359,581 compressed bytes, 6,174,416 uncompressed bytes. SHA-256 261f1ba48a4cf23cbbcbd085216bd025555f904816caa04ebdcff0fa98a582cf.
- 59 tests executed (58 passed, 1 post-staging manifest check skipped). Independent validation against actual pinned Hebrew corpus and app verse field/size caps passed. Mutation checks rejecting a changed heading, wrong donor, changed Hebrew wording and changed original verse passed.
- All target rows touched by the 23 source-specific versification overrides were compared directly with the Hebrew text (model-assisted review). The joins, clause transfers, Psalm title splits and anchor at Hebrew Psalm 49:2 were consistent with the Hebrew verse boundaries. This is not an independent human review of the translation.

Semantic mapping review for other shifted verses and equal-count chapter boundaries and the offline display of complete attribution remain separate release requirements. Data and adaptations are CC BY-SA 4.0. Program code retains its separate license.

For current status, see HANDOVER.md.
