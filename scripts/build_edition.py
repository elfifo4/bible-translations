#!/usr/bin/env python3
"""Candidate-only USFM edition importer. English bridge is not mapping approval."""
import argparse
from collections import defaultdict, Counter
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
from build import ROOT, digest, get_archive, json_bytes, ref, sort_ref
from build_bsb import read_bsb
from rv1909_source import SOURCE_SHA, read_rv1909, provisional_overrides, EMPTY

def map_edition(rows, titles, reference, review):
    expected = {ref(v["book"], v["chapter"], v["verse"]) for v in reference["verses"]}
    bridge = defaultdict(set)
    for v in reference["verses"]:
        for s in v["sourceRefs"]:
            bridge[s].add(ref(v["book"], v["chapter"], v["verse"]))
    overrides = review.get("overrides", {})
    mapped, issues, source_only, changes = {}, [], [], []
    seen, used_titles = set(), set()
    def add(target, text, source, method, join=False):
        if target not in expected or not text.strip() or (target in mapped and not join):
            issues.append({"sourceRef":source,"target":target,"reason":"invalid target, blank or collision"})
            return
        if target in mapped:
            mapped[target]["text"] += " " + text
            if source not in mapped[target]["sourceRefs"]:
                mapped[target]["sourceRefs"].append(source)
            mapped[target]["mappingMethod"] = "reviewedJoin"
        else:
            b,c,n=target.split(".")
            mapped[target]={"book":b,"chapter":int(c),"verse":int(n),"text":text,
                            "sourceRef":source,"sourceRefs":[source],"mappingMethod":method}
    for row in sorted(rows,key=lambda v:sort_ref(v["sourceRef"])):
        s,t=row["sourceRef"],row["text"]
        if s in seen:
            raise ValueError("duplicate source "+s)
        seen.add(s)
        targets=sorted(bridge.get(s,()),key=sort_ref)
        o=overrides.get(s)
        if o is not None:
            if o.get("sourceText")!=t or not o.get("reason"):
                raise ValueError("stale or undocumented override "+s)
            title_parts=o.get("titleSegments",[])
            if title_parts:
                if " ".join(p["text"] for p in title_parts)!=titles.get(s):
                    raise ValueError("title text changed "+s)
                used_titles.add(s)
                for p in title_parts:
                    add(p["target"],p["text"],s,"reviewedSuperscription",p.get("join",False))
            parts=o.get("segments",[])
            if not parts:
                source_only.append({"sourceRef":s,"text":t,"reason":o["reason"]})
            else:
                if " ".join(p["text"] for p in parts)!=t:
                    raise ValueError("override changes source "+s)
                for p in parts:
                    add(p["target"],p["text"],s,"reviewedOverride",p.get("join",False))
            changes.append({"sourceRef":s,"reason":o["reason"],"targets":[p["target"] for p in title_parts+parts]})
            continue
        if row["mappingMethod"]=="alternate" and row["target"] in expected:
            if targets != [row["target"]]:
                changes.append({"sourceRef":s,"explicitTarget":row["target"],"bridgeTargets":targets,"reason":"explicit source alternate differs; review required"})
            # Explicit source numbering is preferable for a diagnostic, not an approval.
            targets=[row["target"]]
        if s in titles:
            if len(targets)==2 and s.startswith("PSA.") and s.endswith(".1"):
                add(targets[0],titles[s],s,"provisionalSuperscription")
                used_titles.add(s)
                add(targets[1],t,s,"provisionalBridge")
                changes.append({"sourceRef":s,"targets":targets,"reason":"provisional title split"})
                continue
            if len(targets)==1 and targets[0]==s:
                add(s,titles[s]+" "+t,s,"provisionalSuperscriptionJoin")
                used_titles.add(s)
                changes.append({"sourceRef":s,"targets":targets,"reason":"provisional title join"})
                continue
            issues.append({"sourceRef":s,"reason":"superscription requires review","targets":targets})
            continue
        if len(targets)==1:
            add(targets[0],t,s,"identity" if targets[0]==s else "provisionalBridge")
            if targets[0]!=s:
                changes.append({"sourceRef":s,"targets":targets,"reason":"provisional numbering bridge"})
        else:
            issues.append({"sourceRef":s,"targets":targets,"reason":"unresolved source-only, split or absent bridge"})
    if set(overrides)-seen:
        raise ValueError("unused overrides")
    audit={"sourceVerseCount":len(rows),"referenceVerseCount":len(expected),"mappedVerseCount":len(mapped),
           "chapterCount":len({k.rsplit(".",1)[0] for k in mapped}),"missing":sorted(expected-mapped.keys(),key=sort_ref),
           "issues":issues,"unusedSuperscriptions":sorted(set(titles)-used_titles,key=sort_ref),
           "sourceOnlyCount":len(source_only),"changes":changes,"byMappingMethod":dict(Counter(x["mappingMethod"] for x in mapped.values())),
           "reviewedOverrides":len(overrides),"releaseReady":False}
    return mapped,audit,source_only

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config",type=Path,default=ROOT/"config/rv1909.json")
    p.add_argument("--source-zip",type=Path)
    p.add_argument("--v1-dir",type=Path,default=ROOT/"build")
    p.add_argument("--out",type=Path,default=ROOT/"edition-candidate")
    a=p.parse_args()
    if a.out.resolve()==a.v1_dir.resolve() or a.v1_dir.resolve() in a.out.resolve().parents:
        raise ValueError("candidate must stay outside Pages directory")
    cfg=json.loads(a.config.read_text())
    reference_path=a.v1_dir/"jps1917/v1/tanakh.json.gz"
    reference_bytes=reference_path.read_bytes()
    approved=json.loads((ROOT/"config/release.json").read_text())
    if digest(reference_bytes)!=approved["approvedPackageSha256"]:
        raise ValueError("reference package hash mismatch")
    reference=json.loads(gzip.decompress(reference_bytes))
    archive=a.source_zip or get_archive(cfg["archive"],ROOT/".cache"/(cfg["sourceId"]+"_usfm.zip"))
    source_bytes=archive.read_bytes()
    sha=digest(source_bytes)
    if cfg.get("sourceSha256") and sha!=cfg["sourceSha256"]:
        raise ValueError("edition source hash changed; re-review required")
    a.out.mkdir(parents=True,exist_ok=True)
    # Preserve public source bytes, never commit them.
    (a.out/"source.zip").write_bytes(source_bytes)
    (a.out/"provenance.json").write_bytes(json_bytes({"sourceSha256":sha,"source":cfg["source"],"archive":cfg["archive"],
       "observedAt":datetime.now(timezone.utc).isoformat(),"referenceSha256":approved["approvedAppReferenceSha256"],
       "sourceDetailsDate":cfg.get("sourceDetailsDate"),"sourceFilesDate":cfg.get("sourceFilesDate"),"license":cfg["license"]}))
    if cfg["id"]=="rv1909":
        if sha!=SOURCE_SHA: raise ValueError("RV1909 source hash changed; re-review required")
        rows,titles=read_rv1909(archive,{v["book"] for v in reference["verses"]})
    else:
        rows,titles=read_bsb(archive)
    (a.out/"source-rows.json.gz").write_bytes(gzip.compress(json_bytes({"verses":rows,"superscriptions":titles}),mtime=0))
    review=json.loads((ROOT/cfg["review"]).read_text())
    if cfg["id"]=="porbr2018":
        from porbr2018_mapping import expand_rules
        review={"overrides":expand_rules(rows,titles,review,sha)}
    if cfg["id"]=="rv1909":
        generated=provisional_overrides(rows,reference)
        generated.update(review.get("overrides",{}))
        review["overrides"]=generated
    mapped,audit,source_only=map_edition(rows,titles,reference,review)
    if cfg["id"]=="rv1909":
        audit["emptySourceMarkers"]=sorted(EMPTY,key=sort_ref)
        source_only=[r for r in source_only if r["text"]]
        audit["sourceOnlyCount"]=len(source_only)
        audit["provisionalOverrides"]=len(generated)
        audit["reviewedOverrides"]=0
        # Distinguish source mapping procedure from independent approval.
        for v in mapped.values():
            v["mappingMethod"]={"reviewedOverride":"sourceOverride","reviewedJoin":"sourceJoin","provisionalBridge":"sourceNumberBridge"}.get(v["mappingMethod"],v["mappingMethod"])
        audit["byMappingMethod"]=dict(Counter(v["mappingMethod"] for v in mapped.values()))
    if cfg["id"]=="porbr2018":
        audit["modelReviewedOverrides"]=len(review["overrides"])
        audit["reviewedOverrides"]=0
        for v in mapped.values():
            v["mappingMethod"]={"reviewedOverride":"sourceOverride","reviewedJoin":"sourceJoin","reviewedSuperscription":"sourceSuperscription"}.get(v["mappingMethod"],v["mappingMethod"])
        audit["byMappingMethod"]=dict(Counter(v["mappingMethod"] for v in mapped.values()))
    edition=cfg["id"]
    path=f"{edition}/v1/tanakh.json.gz"
    payload={"schemaVersion":1,"editionId":edition,"version":1,"source":cfg["source"],"sourceSha256":sha,
             "versification":"bible-rag-hebrew","sourceOnly":source_only,"verses":[mapped[k] for k in sorted(mapped,key=sort_ref)]}
    for field in ("license","licenseUrl","attribution","attributionUrl","modifications"):
        if cfg.get("attribution") and field in cfg:
            payload[field]=cfg[field]
    raw=json_bytes(payload); compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    dest=a.out/path; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(compressed)
    descriptor={"id":edition,"name":cfg["name"],"nativeName":cfg["name"],"language":cfg["language"],"direction":cfg["direction"],
        "canon":"tanakh","version":1,"schemaVersion":1,"license":cfg["license"],"source":cfg["source"],"sourceSha256":sha,
        "referenceSha256":approved["approvedAppReferenceSha256"],"downloadPath":path,"format":"json.gz",
        "sizeBytes":len(compressed),"uncompressedSizeBytes":len(raw),"sha256":digest(compressed),"verseCount":len(mapped),
        "chapterCount":audit["chapterCount"],"versification":"bible-rag-hebrew","supportsPartitioning":False}
    if cfg.get("attribution"):
        for field in ("licenseUrl","attribution","attributionUrl","modifications"):
            descriptor[field]=cfg[field]
    audit.update(sourceSha256=sha,packageSha256=descriptor["sha256"],sizeBytes=len(compressed),uncompressedSizeBytes=len(raw),
                 structurallyComplete=not (audit["missing"] or audit["issues"] or audit["unusedSuperscriptions"]) and len(mapped)==23202 and audit["chapterCount"]==929)
    (a.out/"audit.json").write_bytes(json_bytes(audit))
    (a.out/"candidate-manifest.json").write_bytes(json_bytes({"schemaVersion":1,"editions":[descriptor],"releaseReady":False}))
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in audit.items()},ensure_ascii=False,indent=2))
    print("Candidate only. Mapping review and release approval required.")
if __name__=="__main__":
    main()
