# BDL candidate (not published)

Build using exact pinned source bytes from [repaired USFX mirror](https://raw.githubusercontent.com/seven1m/open-bibles/3c3298f0e12b14f279c3080851e07745d8403d0a/por-bdl.usfx.xml) and [approved JPS v1 bridge](https://elfifo4.github.io/bible-translations/jps1917/v1/tanakh.json.gz). Both are checked against independent pinned digests by the builder.

    python -m unittest discover -s tests -v
    python scripts/build_bdl.py --source por-bdl.usfx.xml --reference jps-v1.gz --out /tmp/bdl-candidate

The diagnostic writes source rows and an unapproved JSON.gz with metadata and attribution audit. Whitespace is normalized by collapsing Unicode whitespace to one ASCII space and trimming; no Unicode normalization or invisible-character deletion is performed. Footnotes are separate ordered fields, interludes retained in text, Psalm superscriptions mapped provisionally and separately preserved; non-scriptural headings and book/chapter metadata are not verse text. Exact normalized source reconstruction is checked once source mapping issues are resolved. Original pinned bytes are authoritative. No candidate manifest is generated for the application; never copy diagnostic output into Pages.

Results on the real corpus: 23,201/23,202 Hebrew target IDs, 23,145/23,145 source rows reconstructed, 929 chapters, 3 source-only variants. Source lacks Psalm 49's biblical superscription (Hebrew PSA.49.1). No synthetic verse or alternate translation inserted. Source restoration and semantic mapping review are not complete. Offline complete attribution remains a separate release requirement. Data and adaptations are CC BY-SA 4.0; program code retains its separate license.

For current blocker and exact hashes, see HANDOVER.md.
