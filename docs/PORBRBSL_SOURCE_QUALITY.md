# Step 2 — source quality gate (2026-12-17)

## Decision
Do not release BPM (porbrbsl) as-is. The current public publisher HTML contains obvious extraneous translation-instruction prose in NUM 13:33, JER 1:19, LAM 2:22. The official full USFM ZIP is still inaccessible from the assistant runtime (curl DNS and download tool failed). Found a pinned *complete publisher USFX export* in seven1m/open-bibles, not the older normalized research text. README identifies source as eBible.org and source revision 2026-10-08. Read entire XML through GitHub and inspected verse markers and text. The USFX directly confirms contamination is part of those verse bodies before the closing ve marker, not a website banner. LUK 7:50 (out of Tanakh scope) also contains such prose. This is evidence of source contamination, not conclusive proof of how it was produced. Do not silently strip or publish. No evidence that a later revision fixes these defects; official copyright page reports source files 2026-10-13, and indexed public HTML still shows the defects.

## Evidence
- https://ebible.org/porbrbsl/NUM13.htm
- https://ebible.org/porbrbsl/JER01.htm
- https://ebible.org/porbrbsl/LAM02.htm
- https://ebible.org/porbrbsl/LUK07.htm
- https://ebible.org/porbrbsl/copyright.htm
- https://github.com/seven1m/open-bibles/blob/3c3298f0e12b14f279c3080851e07745d8403d0a/por-bpm.usfx.xml

Pinned mirror commit 3c3298f0e12b14f279c3080851e07745d8403d0a. Preliminary scan matched v bcv markers through ve, removed f/x notes and markup for inspection only. Not a production XML parser or complete semantic review. All 39 books, 929 chapters, 23,145 verse rows, zero duplicate IDs or empty text in this scan. Both prior omissions are present in the BPM export. Target 23,202 IDs still needs split/join/title review. Three exact contaminations in Tanakh: NUM.13.33, JER.1.19, LAM.2.22. Two other broad-pattern hits are ordinary scriptural phrases. No release artifact built, no tests claimed.

## Alternative source preflight
Same pinned mirror provides full USFX for Almeida Revista e Corrigida (Lisbon 1911), Bíblia Desbloqueada Literal (Brazilian Portuguese, Wycliffe Associates 6.10, CC BY-SA 4.0), and Biblica Open Nova Bíblia Viva (Brazilian Portuguese, CC BY-SA 4.0). See JSON audit. ARC1911 and BDL both contain the earlier omitted clauses and showed no hits for the narrow instruction-contamination patterns, with 23,145 rows each. ARC1911 is public domain according to mirror, but preserves historical Portuguese spelling, not specifically modern Brazilian; source history and rights need verification. BDL is more suitable linguistically and literal, but license/share-alike and offline app attribution require separate review; source mirror documents restoring 2SA 17:5–7 from prior revision. ONBV is freer paraphrase and lacks the 1SA 21:1 Hebrew clause at the sampled adjacent source boundary; not a preferred option. A narrow scan is not a guarantee of source quality. No edition switch approved or executed here.

Next: verify candidate rights/edition provenance and assess 1911 vs modern BDL (including available app attribution support). Select an edition explicitly, then parse full source, map and test. Keep this branch diagnostic; do not touch main, existing catalog, app or previous PR #14.
