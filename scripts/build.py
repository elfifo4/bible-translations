#!/usr/bin/env python3
"""Build a JPS candidate; never silently publish an unaudited mapping."""
import argparse
import gzip
import hashlib
import json
import re
import urllib.request
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
JPS_URL = "https://ebible.org/Scriptures/engjps_usfm.zip"
SOURCE = "https://ebible.org/Bible/details.php?id=engjps"
REF_URL = "https://github.com/openscriptures/morphhb/archive/refs/tags/v.2.2.zip"
USFM = "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL".split()
OSIS = "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split()
BOOK_MAP = dict(zip(OSIS, USFM))
BOOK_MAP.update({"Est": "EST", "Cant": "SNG", "Qohelet": "ECC"})
REF_PATTERN = re.compile(r"^([A-Z1-3]{3})\.([1-9]\d*)\.([1-9]\d*)$")
ALT = re.compile(r"^\(?(\d+)[-:.](\d+)\)?$")
MARKER = re.compile(r"\\([+a-zA-Z][a-zA-Z0-9+-]*\*?)")
MAX_ZIP_BYTES = 100 * 1024 * 1024
APP_REF_URL = "https://raw.githubusercontent.com/elfifo4/bible-rag/de8f8068857c766ae035b870f148229c059ad5de/data/processed/all_verses.jsonl"
APP_BOOKS = "GEN EXO LEV NUM DEU JOS JDG 1SA 2SA 1KI 2KI ISA JER EZK HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL PSA PRO JOB SNG RUT LAM ECC EST DAN EZR NEH 1CH 2CH".split()
INLINE_ALT = re.compile(r"\((\d+)-(\d+)\)")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")

def get_archive(url, dest):
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "BibleTranslations/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            content = response.read(MAX_ZIP_BYTES + 1)
        if len(content) > MAX_ZIP_BYTES:
            raise ValueError("Download too large")
        temp = dest.with_suffix(".tmp")
        temp.write_bytes(content)
        temp.replace(dest)
    return dest

def ref(book, chapter, verse):
    value = f"{book}.{chapter}.{verse}"
    if book not in USFM or not REF_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid ref {value}")
    return value

def sort_ref(value):
    book, chapter, verse = value.split(".")
    return (USFM.index(book), int(chapter), int(verse))

def parse_alt(value, chapter):
    value = value.strip().strip("()")
    if value.isdigit():
        return int(chapter), int(value)
    match = ALT.fullmatch(value)
    if match:
        return int(match[1]), int(match[2])
    raise ValueError(f"Unsupported alternate reference {value!r}")

def parse_usfm(text):
    """Line-oriented USFM with explicit rejection of unsupported verse markup."""
    id_match = re.search(r"(?m)^\\id\s+(\S+)", text)
    if not id_match or id_match[1] not in USFM:
        return []
    book = id_match[1]
    chapter = None
    alt_chapter = None
    current = None
    output = []
    paragraph = re.compile(r"^\\(?:p|m|q\d*|pi\d*|mi|nb|b|pc|pr|cls|li\d*|qr|qc|qm\d*|po|pm|pmo|pmc|pmr)(?:\s+|$)")
    headings = re.compile(r"^\\(?:s\d*|ms\d*|mr|r|d|sp|sr|cl|cp|cd|mt\d*|mte\d*|is\d*|ip|ie|rem)(?:\s+|$)")
    def flush():
        nonlocal current
        if current is None:
            return
        source, chap, v, achap, chunks = current
        raw = " ".join(chunks)
        raw = re.sub(r"\\(?:f|fe|x)\s.*?\\(?:f|fe|x)\*", "", raw, flags=re.S)
        alts = []
        def remove_alt(match):
            alts.append(parse_alt(match[2], achap))
            return ""
        raw = re.sub(r"\\(va|vp)\s+([^\\]+)\\\1\*", remove_alt, raw)
        m = re.match(r"\s*\((\d+[-:.]\d+)\)\s*", raw)
        if m:
            alts.append(parse_alt(m[1], achap))
            raw = raw[m.end():]
        if len(set(alts)) > 1:
            raise ValueError(f"Conflicting alternate refs at {source}: {alts}")
        raw = re.sub(r"\\(?:w|\\+w)\s+([^\\|]+)(?:\|[^\\]*)?\\(?:w|\\+w)\*", r"\1", raw)
        raw = re.sub(r"\\\+?(?:add|nd|wj|it|bd|bdit|em|sc|sup|ord|qt|k|tl|pn|pro|sig|no|bk|dc|rq|qs|qac|sls|litl)\*?\s?", "", raw)
        if "\\" in raw:
            raise ValueError(f"Unsupported markup at {source}: {raw[:150]}")
        clean = " ".join(raw.split())
        if not clean:
            raise ValueError(f"Empty verse {source}")
        c, n = alts[0] if alts else (achap, v)
        output.append({"sourceRef": source, "target": ref(book, c, n),
                       "mappingMethod": "alternate" if alts or achap != chap else "identity",
                       "text": clean})
        current = None
    for line in text.splitlines():
        line = line.strip().lstrip("\ufeff")
        if not line:
            continue
        if line.startswith("\\c "):
            flush()
            m = re.fullmatch(r"\\c\s+(\d+)(?:\s+\\ca\s+(\d+)\\ca\*)?", line)
            if not m:
                raise ValueError(f"Unsupported chapter marker: {line}")
            chapter = int(m[1])
            alt_chapter = int(m[2] or m[1])
        elif line.startswith("\\ca "):
            m = re.fullmatch(r"\\ca\s+(\d+)\\ca\*", line)
            if not m or chapter is None or current is not None:
                raise ValueError(f"Unsupported chapter alternate: {line}")
            alt_chapter = int(m[1])
        elif line.startswith("\\v "):
            flush()
            m = re.fullmatch(r"\\v\s+(\d+)(?:\s+(.*))?", line)
            if not m or chapter is None:
                raise ValueError(f"Unsupported verse marker: {line}")
            v = int(m[1])
            current = (ref(book, chapter, v), chapter, v, alt_chapter, [m[2] or ""])
        elif current:
            if headings.match(line):
                flush()
            elif paragraph.match(line):
                current[4].append(paragraph.sub("", line))
            else:
                current[4].append(line)
    flush()
    return output

def source_rows(path):
    out = []
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            if item.filename.lower().endswith((".usfm", ".sfm")):
                out.extend(parse_usfm(z.read(item).decode("utf-8-sig")))
    ids = [r["sourceRef"] for r in out]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate source IDs")
    if {v.split(".")[0] for v in ids} != set(USFM) or len(ids) < 23000:
        raise ValueError(f"Unexpected JPS inventory ({len(ids)} verses)")
    return out

def reference_ids(path):
    ids = set()
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not re.search(r"(?:^|/)wlc/[^/]+\.xml$", name, re.I):
                continue
            root = ET.fromstring(z.read(name))
            for v in root.iter():
                if v.tag.split("}")[-1] != "verse" or "osisID" not in v.attrib:
                    continue
                for ident in v.attrib["osisID"].split():
                    b, c, n = ident.split(".")
                    key = ref(BOOK_MAP[b], int(c), int(n))
                    if key in ids:
                        raise ValueError(f"Duplicate Hebrew ref {key}")
                    ids.add(key)
    if len(ids) < 23000 or len({x.rsplit(".", 1)[0] for x in ids}) != 929:
        raise ValueError(f"Invalid Hebrew reference inventory: {len(ids)} verses")
    return ids

def app_reference_ids(path):
    ids = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        verse = json.loads(line)
        m = re.match(r"^_(\d{2})_", verse["verse_id"])
        if not m:
            raise ValueError(f"Unknown app verse ID {verse['verse_id']}")
        book = APP_BOOKS[int(m[1]) - 1]
        key = ref(book, verse["chapter"], verse["verse"])
        if key in ids:
            raise ValueError(f"Duplicate app ref {key}")
        ids.add(key)
    if len(ids) < 23000 or len({x.rsplit(".", 1)[0] for x in ids}) != 929:
        raise ValueError(f"Invalid app corpus inventory: {len(ids)} verses")
    return ids

def split_inline(row):
    """Explicit Hebrew reference labels embedded within a single English verse."""
    raw_text = row["text"]
    if row["sourceRef"] in {"PSA.1.1","PSA.42.1","PSA.73.1","PSA.90.1","PSA.107.1"}:
        raw_text = re.sub(r"^BOOK [IVX]+\s+", "", raw_text)
    first = INLINE_ALT.match(raw_text)
    if first:
        # A published section title can precede the first alternate marker.
        row = dict(row, target=ref(row["sourceRef"].split(".")[0],int(first[1]),int(first[2])))
        raw_text = raw_text[first.end():].lstrip()
    book = row["sourceRef"].split(".")[0]
    parts = []
    target = row["target"]
    start = 0
    for m in INLINE_ALT.finditer(raw_text):
        text = raw_text[start:m.start()].strip()
        if not text:
            raise ValueError(f"Empty segment at {row['sourceRef']}")
        parts.append((target, text))
        target = ref(book, int(m[1]), int(m[2]))
        start = m.end()
    tail = raw_text[start:].strip()
    if not tail:
        raise ValueError(f"Empty final segment at {row['sourceRef']}")
    parts.append((target, tail))
    return parts

def app_adjust(row, parts):
    """Reviewed differences between source and Bible-RAG Hebrew inventory."""
    book, chapter, v = row["sourceRef"].split(".")
    chapter, v = int(chapter), int(v)
    if book == "EXO" and chapter == 20:
        target = 1 if v == 1 else 2 if v <= 3 else v-1 if v <= 12 else 12 if v <= 16 else v-4
        return [(ref(book,chapter,target),row["text"])], "reviewedAppAdjustment"
    if book == "DEU" and chapter == 5:
        target = v if v <= 5 else 6 if v <= 7 else v-1 if v <= 16 else 16 if v <= 20 else v-4
        return [(ref(book,chapter,target),row["text"])], "reviewedAppAdjustment"
    if row["sourceRef"] == "NUM.26.1":
        return [(ref(book,26,1), " ".join(t for _,t in parts))], "reviewedAppAdjustment"
    if book == "JOS" and chapter == 21:
        if v in (36, 37):
            return [], "sourceOnlyTextualVariant"
        if v >= 38:
            return [(ref(book,chapter,v-2),row["text"])], "reviewedAppAdjustment"
    if book == "1SA" and ((chapter == 23 and v == 29) or chapter == 24):
        return [(row["sourceRef"],row["text"])], "reviewedAppAdjustment"
    if book == "JER" and chapter == 31:
        target = "JER.30.25" if v == 1 else ref(book,31,v-1)
        return [(target,row["text"])], "reviewedAppAdjustment"
    if book == "PSA" and chapter == 70:
        if v == 1:
            heading, sep, text = row["text"].partition("O God, to deliver me,")
            if not sep or not heading.strip():
                raise ValueError("Psalm 70:1 reviewed split no longer matches source")
            return [(ref(book,70,1),heading.strip()),(ref(book,70,2),sep+text)], "reviewedAppAdjustment"
        return [(ref(book,70,v+1),row["text"])], "reviewedAppAdjustment"
    if book == "NEH" and chapter == 7:
        if v == 68:
            # Horses and mules: JPS contains a textual variant absent in this Hebrew corpus.
            return [], "sourceOnlyTextualVariant"
        if v >= 69:
            return [(ref(book,chapter,v-1),row["text"])], "reviewedAppAdjustment"
    return parts, "inlineAlternate" if len(parts) > 1 else row["mappingMethod"]

REVIEWED_JOINS = {"EXO.20.2", "EXO.20.12", "DEU.5.6", "DEU.5.16", "PSA.13.6", "ISA.63.19"}

def map_app_rows(rows, expected, overrides):
    mapped, collisions, source_only = {}, [], []
    unknown = set(overrides) - {r["sourceRef"] for r in rows}
    if unknown:
        raise ValueError(f"Unknown overrides: {sorted(unknown)}")
    for row in sorted(rows, key=lambda r: sort_ref(r["sourceRef"])):
        source = row["sourceRef"]
        parts, method = app_adjust(row, split_inline(row))
        if source in overrides:
            override = overrides[source]
            targets = override["targets"]
            if not override.get("reason") or len(targets) != len(parts):
                raise ValueError(f"Override must map each existing segment: {source}")
            parts = [(target, part[1]) for target,part in zip(targets,parts)]
            method = "reviewedOverride"
        if not parts:
            source_only.append({"sourceRef":source, "text":row["text"], "reason":method})
        for key, text in parts:
            book, chapter, verse = key.split(".")
            ref(book,chapter,verse)
            if key in mapped:
                if key not in REVIEWED_JOINS:
                    collisions.append({"target":key,"sources":mapped[key]["sourceRefs"]+[source]})
                    continue
                mapped[key]["text"] += " " + text
                mapped[key]["sourceRefs"].append(source)
                mapped[key]["mappingMethod"] = "reviewedJoin"
                continue
            mapped[key] = {"book":book,"chapter":int(chapter),"verse":int(verse),
                           "text":text,"sourceRef":source,"sourceRefs":[source],"mappingMethod":method}
    audit = {"sourceVerseCount":len(rows),"referenceVerseCount":len(expected),
             "mappedVerseCount":len(mapped),"missing":sorted(expected-mapped.keys(),key=sort_ref),
             "extra":sorted(mapped.keys()-expected,key=sort_ref),"collisions":collisions,
             "sourceOnly":[{"sourceRef":r["sourceRef"],"reason":r["reason"]} for r in source_only],
             "alternateCount":sum(r["mappingMethod"]=="alternate" for r in rows),
             "overrideCount":len(overrides)}
    return mapped,audit,source_only

def map_rows(rows, expected, overrides):
    mapped = {}
    collisions = []
    unknown = set(overrides) - {r["sourceRef"] for r in rows}
    if unknown:
        raise ValueError(f"Unknown overrides: {sorted(unknown)}")
    for row in rows:
        source = row["sourceRef"]
        override = overrides.get(source)
        if override is not None:
            targets = override["targets"]
            if not override.get("reason") or not targets or len(targets) != len(set(targets)):
                raise ValueError(f"Bad override {source}")
        else:
            targets = [row["target"]]
        for key in targets:
            book, chapter, verse = key.split(".")
            ref(book, chapter, verse)
            if key in mapped:
                collisions.append({"target": key, "sources": [mapped[key]["sourceRef"], source]})
                continue
            mapped[key] = {"book": book, "chapter": int(chapter), "verse": int(verse),
                           "text": row["text"], "sourceRef": source,
                           "mappingMethod": "reviewedOverride" if override else row["mappingMethod"]}
    missing = sorted(expected - mapped.keys(), key=sort_ref)
    extra = sorted(mapped.keys() - expected, key=sort_ref)
    audit = {"sourceVerseCount": len(rows), "referenceVerseCount": len(expected),
             "mappedVerseCount": len(mapped), "missing": missing, "extra": extra,
             "collisions": collisions, "alternateCount": sum(r["mappingMethod"] == "alternate" for r in rows),
             "overrideCount": len(overrides)}
    return mapped, audit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jps-zip", type=Path)
    parser.add_argument("--reference-zip", type=Path)
    parser.add_argument("--app-reference", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT/"build")
    parser.add_argument("--release", action="store_true", help="Require reviewed hashes and full coverage")
    args = parser.parse_args()
    config = json.loads((ROOT/"config/release.json").read_text())
    overrides = json.loads((ROOT/"config/overrides.json").read_text())
    jps = args.jps_zip or get_archive(JPS_URL, ROOT/".cache/engjps_usfm.zip")
    reference = args.reference_zip or get_archive(REF_URL, ROOT/".cache/oshb-v2.2.zip")
    jps_hash, reference_hash = digest(jps.read_bytes()), digest(reference.read_bytes())
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"source-hashes.json").write_bytes(json_bytes({"jps": jps_hash, "reference": reference_hash}))
    app_reference = args.app_reference or get_archive(APP_REF_URL, ROOT/".cache/app-reference.jsonl")
    app_hash = digest(app_reference.read_bytes())
    rows, wlc = source_rows(jps), reference_ids(reference)
    expected = app_reference_ids(app_reference)
    mapped, audit, source_only = map_app_rows(rows, expected, overrides)
    audit["appReferenceSha256"] = app_hash
    audit["wlcReferenceVerseCount"] = len(wlc)
    audit["appVsWlcOnlyApp"] = sorted(expected-wlc,key=sort_ref)
    audit["appVsWlcOnlyWlc"] = sorted(wlc-expected,key=sort_ref)
    # Preserve every upstream source verse in the private-to-run candidate artifact, even if mapping has an issue.
    (args.out/"source-rows.json.gz").write_bytes(gzip.compress(json_bytes(rows),compresslevel=9,mtime=0))
    (args.out/"engjps_usfm.zip").write_bytes(jps.read_bytes())
    audit["sourceSha256"] = jps_hash
    audit["referenceSha256"] = reference_hash
    audit["anchorChecks"] = {
        "GEN.1.1": mapped.get("GEN.1.1", {}).get("sourceRef") == "GEN.1.1",
        "JOL.4.1": mapped.get("JOL.4.1", {}).get("sourceRef") == "JOL.3.1",
        "MAL.3.19": mapped.get("MAL.3.19", {}).get("sourceRef") == "MAL.4.1",
        "PSA.3.1": "A Psalm of David" in mapped.get("PSA.3.1", {}).get("text", ""),
        "PSA.3.2": "how many are mine adversaries" in mapped.get("PSA.3.2", {}).get("text", ""),
        "EXO.20.12": "Thou shalt not murder" in mapped.get("EXO.20.12", {}).get("text", "") and "Thou shalt not steal" in mapped.get("EXO.20.12", {}).get("text", ""),
        "JOS.21.36": "Gad" in mapped.get("JOS.21.36", {}).get("text", ""),
        "1SA.23.29": "En-gedi" in mapped.get("1SA.23.29", {}).get("text", ""),
        "JER.30.25": "families of Israel" in mapped.get("JER.30.25", {}).get("text", ""),
        "PSA.42.1": "sons of Korah" in mapped.get("PSA.42.1", {}).get("text", "") and "BOOK II" not in mapped.get("PSA.42.1", {}).get("text", ""),
        "PSA.70.6": "poor and needy" in mapped.get("PSA.70.6", {}).get("text", "")
    }
    (args.out/"audit.json").write_bytes(json_bytes(audit))
    print(json.dumps({k: len(v) if isinstance(v, list) else v for k, v in audit.items()}, indent=2))
    edition, version = config["editionId"], config["version"]
    path = f"{edition}/v{version}/tanakh.json.gz"
    raw = json_bytes({"schemaVersion": 1, "editionId": edition, "version": version, "source": SOURCE,
                      "sourceSha256": jps_hash, "versification": "bible-rag-hebrew",
                      "sourceOnly": source_only, "verses": [mapped[k] for k in sorted(mapped, key=sort_ref)]})
    compressed = gzip.compress(raw, compresslevel=9, mtime=0)
    package_hash = digest(compressed)
    target = args.out/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(compressed)
    manifest = {"schemaVersion": 1, "editions": [{"id": edition, "name": "JPS Tanakh 1917",
                "language": "en", "version": version, "canon": "tanakh", "license": "Public Domain",
                "source": SOURCE, "sourceSha256": jps_hash, "downloadPath": path,
                "format": "json.gz", "sizeBytes": len(compressed), "uncompressedSizeBytes": len(raw),
                "sha256": package_hash, "verseCount": len(mapped),
                "chapterCount": len({k.rsplit(".", 1)[0] for k in mapped}), "versification": "bible-rag-hebrew", "referenceSha256": app_hash}]}
    (args.out/"candidate-manifest.json").write_bytes(json_bytes(manifest))
    print("Package SHA-256:", package_hash)
    if args.release:
        if (audit["missing"] or audit["extra"] or audit["collisions"] or not all(audit["anchorChecks"].values())
                or config["appReferenceReviewed"] is not True
                or config["approvedJpsSha256"] != jps_hash
                or config["approvedReferenceSha256"] != reference_hash
                or config.get("approvedAppReferenceSha256") != app_hash
                or config["approvedPackageSha256"] != package_hash):
            raise SystemExit("RELEASE BLOCKED: unresolved coverage, anchors, or review hashes")
        (args.out/"manifest.json").write_bytes(json_bytes(manifest))
        (args.out/".nojekyll").touch()
        (args.out/"NOTICE.md").write_bytes((ROOT/"NOTICE.md").read_bytes())
        print("Release gates passed.")

if __name__ == "__main__":
    main()
