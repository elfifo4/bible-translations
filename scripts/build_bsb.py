#!/usr/bin/env python3
"""Build a separate BSB Old Testament candidate; publication is fail-closed."""
import argparse
import gzip
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path

from build import ROOT, USFM, digest, get_archive, json_bytes, parse_usfm, ref, sort_ref

SOURCE = "https://ebible.org/bible/details.php?id=engbsb"
ARCHIVE = "https://ebible.org/Scriptures/engbsb_usfm.zip"

def read_bsb(path):
    rows, titles = [], {}
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not name.lower().endswith((".usfm", ".sfm")):
                continue
            text = z.read(name).decode("utf-8-sig")
            ident = re.search(r"(?m)^\\id\s+(\S+)", text)
            if not ident or ident[1] not in USFM:
                continue  # Never import New Testament books.
            if ident[1] == "PSA":
                chapter = None
                for line in text.splitlines():
                    m = re.match(r"\s*\\c\s+(\d+)", line)
                    if m:
                        chapter = int(m[1])
                    m = re.match(r"\s*\\d\s+(.+)", line)
                    if m and chapter is not None:
                        key = ref("PSA", chapter, 1)
                        # Reuse strict inline USFM cleaning, including footnotes.
                        cleaned = parse_usfm("\\id GEN\n\\c 1\n\\v 1 "+m[1])[0]["text"]
                        titles[key] = " ".join(filter(None,(titles.get(key),cleaned)))
            # qa is a Psalm acrostic section heading, not a verse.
            text = re.sub(r"(?m)^\s*\\qa(?:\s+[^\r\n]*)?\r?$", "", text)
            rows.extend(parse_usfm(text))
    ids = [r["sourceRef"] for r in rows]
    if len(ids) != len(set(ids)) or {s.split(".")[0] for s in ids} != set(USFM):
        raise ValueError("Incomplete or duplicate BSB Old Testament source")
    return rows, titles

def candidate(rows, titles, jps, overrides, combined_titles=()):
    # JPS source numbers are only a provisional English-versification bridge.
    # Every non-trivial mapping needs edition-specific review; never copy JPS text.
    source_to_targets = defaultdict(list)
    expected = set()
    for v in jps["verses"]:
        target = ref(v["book"], v["chapter"], v["verse"])
        expected.add(target)
        for source in v["sourceRefs"]:
            source_to_targets[source].append(target)
    original_only = {r["sourceRef"] for r in jps["sourceOnly"]}
    mapped, issues, source_only = {}, [], []
    seen, used_titles, reviewed = set(), set(), set()
    combined_titles = set(combined_titles)
    def add(target, text, source, method):
        if target not in expected or not text.strip():
            issues.append({"sourceRef":source,"target":target,"reason":"invalid target or empty text"})
            return
        if target in mapped:
            if method != "reviewedJoin":
                issues.append({"sourceRef":source,"target":target,"reason":"unapproved join"})
                return
            mapped[target]["text"] += " " + text
            mapped[target]["sourceRefs"].append(source)
            mapped[target]["mappingMethod"] = method
            return
        b,c,v = target.split(".")
        mapped[target] = {"book":b,"chapter":int(c),"verse":int(v),"text":text,
                          "sourceRef":source,"sourceRefs":[source],"mappingMethod":method}
    for r in sorted(rows,key=lambda x:sort_ref(x["sourceRef"])):
        source, text = r["sourceRef"], r["text"]
        seen.add(source)
        targets = sorted(set(source_to_targets.get(source, [])),key=sort_ref)
        override = overrides.get(source)
        if override is not None:
            reviewed.add(source)
            if not override.get("reason"):
                raise ValueError(f"Missing review reason for {source}")
            if override.get("sourceText") != text:
                raise ValueError(f"Stale source text review for {source}")
            title_segments = override.get("titleSegments", [])
            if title_segments:
                if " ".join(x["text"] for x in title_segments) != titles.get(source):
                    raise ValueError(f"Stale or incomplete superscription review for {source}")
                for segment in title_segments:
                    add(segment["target"],segment["text"],source,"reviewedSuperscription")
                used_titles.add(source)
            segments = override.get("segments", [])
            if not segments:
                source_only.append({"sourceRef":source,"text":text,"reason":override["reason"]})
                continue
            if " ".join(s["text"] for s in segments) != text:
                raise ValueError(f"Reviewed segments must preserve entire source text: {source}")
            for s in segments:
                add(s["target"],s["text"],source,"reviewedJoin" if s.get("join") else "reviewedOverride")
            continue
        if len(targets) == 2 and targets[0] in titles and source.startswith("PSA.") and source.endswith(".1"):
            # BSB prints the superscription separately from verse 1.
            title = targets[0]
            used_titles.add(title)
            add(title,titles[title],source,"superscription")
            add(targets[1],text,source,"provisionalEnglishBridge")
        elif len(targets) == 1 and targets[0] not in mapped:
            if source in combined_titles:
                if source not in titles or targets[0]!=source:
                    raise ValueError(f"Reviewed combined superscription no longer matches {source}")
                used_titles.add(source)
                text = titles[source] + " " + text
            add(targets[0],text,source,"reviewedSuperscriptionJoin" if source in combined_titles else "identity" if targets[0]==source else "provisionalEnglishBridge")
            if r["mappingMethod"] == "alternate" and r["target"] != targets[0]:
                issues.append({"sourceRef":source,"target":targets[0],"reason":"explicit BSB alternate disagrees with bridge","bsbAlternate":r["target"]})
        else:
            issues.append({"sourceRef":source,"targets":targets,
                "reason":"source-only variant requires review" if source in original_only else "unresolved split/join or source numbering"})
    if combined_titles-used_titles:
        raise ValueError(f"Unused reviewed combined titles: {sorted(combined_titles-used_titles)}")
    unknown = set(overrides)-reviewed
    if unknown:
        raise ValueError(f"Unknown source overrides: {sorted(unknown)}")
    known_source = set(source_to_targets) | original_only
    missing_source = sorted(known_source-seen,key=sort_ref)
    unexpected_source = sorted(seen-known_source,key=sort_ref)
    missing = sorted(expected-mapped.keys(),key=sort_ref)
    audit = {"sourceVerseCount":len(rows),"mappedVerseCount":len(mapped),
             "referenceVerseCount":len(expected),"missing":missing,"issues":issues,
             "missingJpsSourceRefs":missing_source,"unexpectedSourceRefs":unexpected_source,"unusedSuperscriptions":sorted(set(titles)-used_titles,key=sort_ref),
             "sourceOnlyCount":len(source_only)}
    return mapped, audit, source_only

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--bsb-zip",type=Path)
    p.add_argument("--out",type=Path,default=ROOT/"build")
    p.add_argument("--release",action="store_true")
    args=p.parse_args()
    cfg=json.loads((ROOT/"config/bsb-release.json").read_text())
    review=json.loads((ROOT/"config/bsb-overrides.json").read_text())
    overrides=review.get("overrides",{})
    jps_path=args.out/"jps1917/v1/tanakh.json.gz"
    jps=json.loads(gzip.decompress(jps_path.read_bytes()))
    archive=args.bsb_zip or get_archive(ARCHIVE,ROOT/".cache/engbsb_usfm.zip")
    source_hash=digest(archive.read_bytes())
    rows,titles=read_bsb(archive)
    mapped,audit,source_only=candidate(rows,titles,jps,overrides,review.get("combinedSuperscriptions",[]))
    anchors = {"GEN.1.1":"In the beginning", "JOL.4.1":"restore Judah and Jerusalem", "MAL.3.19":"burning like a furnace", "PSA.3.1":"Absalom", "PSA.3.2":"my foes", "PSA.51.2":"Nathan the prophet", "PSA.51.3":"Have mercy on me", "EXO.20.12":"You shall not steal", "1SA.21.1":"Jonathan went back into the city", "JOS.21.36":"tribe of Gad", "ISA.63.19":"rend the heavens"}
    audit["anchorChecks"]={k:phrase in mapped.get(k,{}).get("text","") for k,phrase in anchors.items()}
    audit["sourceSha256"]=source_hash
    audit["jpsReferencePackageSha256"]=digest(jps_path.read_bytes())
    # Preserve all source text and headings for review, including unresolved rows.
    (args.out/"bsb-source-rows.json.gz").write_bytes(gzip.compress(json_bytes({"verses":rows,"superscriptions":titles}),compresslevel=9,mtime=0))
    (args.out/"bsb-audit.json").write_bytes(json_bytes(audit))
    version=cfg["version"]
    path=f"bsb/v{version}/tanakh.json.gz"
    raw=json_bytes({"schemaVersion":1,"editionId":"bsb","version":version,"source":SOURCE,
                    "sourceSha256":source_hash,"versification":"bible-rag-hebrew",
                    "sourceOnly":source_only,"verses":[mapped[k] for k in sorted(mapped,key=sort_ref)]})
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    target=args.out/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(compressed)
    jps_manifest=json.loads((args.out/"candidate-manifest.json").read_text())
    entry={"id":"bsb","name":"Berean Standard Bible (Old Testament)","language":"en",
           "version":version,"canon":"tanakh","license":"Public Domain","source":SOURCE,
           "sourceSha256":source_hash,"downloadPath":path,"format":"json.gz",
           "sizeBytes":len(compressed),"uncompressedSizeBytes":len(raw),"sha256":digest(compressed),
           "verseCount":len(mapped),"chapterCount":len({k.rsplit(".",1)[0] for k in mapped}),
           "versification":"bible-rag-hebrew","referenceSha256":jps_manifest["editions"][0]["referenceSha256"]}
    (args.out/"bsb-candidate-manifest.json").write_bytes(json_bytes({"schemaVersion":1,"editions":[entry]}))
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in audit.items()},indent=2))
    print("BSB package SHA-256:",entry["sha256"])
    if args.release:
        # Existing JPS release gate must have already created a valid manifest.
        manifest_path=args.out/"manifest.json"
        manifest=json.loads(manifest_path.read_text())
        if manifest["editions"] != jps_manifest["editions"] or len(manifest["editions"])!=1:
            raise SystemExit("BSB RELEASE BLOCKED: expected approved JPS-only manifest")
        if (audit["missing"] or audit["issues"] or audit["missingJpsSourceRefs"] or audit["unexpectedSourceRefs"] or audit["unusedSuperscriptions"] or not all(audit["anchorChecks"].values())
                or cfg["mappingReviewed"] is not True or cfg["approvedSourceSha256"]!=source_hash
                or cfg["approvedPackageSha256"]!=entry["sha256"]
                or cfg["approvedJpsPackageSha256"]!=audit["jpsReferencePackageSha256"]):
            raise SystemExit("BSB RELEASE BLOCKED: unresolved mapping or approval hashes")
        manifest["editions"].append(entry)
        manifest_path.write_bytes(json_bytes(manifest))
        print("Joint catalog approved.")

if __name__=="__main__":
    main()
