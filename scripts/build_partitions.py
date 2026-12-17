#!/usr/bin/env python3
"""Build non-publishable v2 candidates from verified immutable v1 payloads.
Run after build.py --release and build_bsb.py --release, or use downloaded v1 files.
"""
import argparse
import gzip
import json
import shutil
from pathlib import Path
from collections import Counter, defaultdict
from build import ROOT, digest, json_bytes, ref, sort_ref, get_archive, APP_REF_URL, REF_URL
from partition_hebrew import ALGORITHM, reference_rows, licensed_rows, compare_sources
from partition_alignment import LexicalModel, propose, parts_for

def read_json(path):
    return json.loads(path.read_bytes())

def load_v1(path, expected_hash, edition):
    data=path.read_bytes()
    if digest(data)!=expected_hash:
        raise ValueError("immutable v1 digest mismatch: "+edition)
    raw=json.loads(gzip.decompress(data))
    if raw["editionId"]!=edition or raw["version"]!=1 or raw["schemaVersion"]!=1:
        raise ValueError("unexpected v1 identity")
    return raw

def key(v):
    return ref(v["book"],v["chapter"],v["verse"])

def validate(original,candidate,hebrew):
    rows=original["verses"]
    new=candidate["verses"]
    ids=[key(v) for v in new]
    if len(ids)!=23202 or len(set(ids))!=23202 or set(ids)!=set(hebrew):
        raise ValueError("bad candidate verse inventory")
    if len({i.rsplit(".",1)[0] for i in ids})!=929:
        raise ValueError("bad chapter inventory")
    fields={"splitOffsets","partitionStatus","hebrewPartCount","partitionMethod","partitionConfidence"}
    if {k:v for k,v in candidate.items() if k not in {"verses","version","schemaVersion","partitionAlgorithmVersion","partitionSource"}} != {k:v for k,v in original.items() if k not in {"verses","version","schemaVersion"}}:
        raise ValueError("changed v1 payload metadata")
    for old,v in zip(rows,new):
        if {k:x for k,x in v.items() if k not in fields}!=old or not v["text"].strip():
            raise ValueError("modified v1 row")
        status=v["partitionStatus"]
        offsets=v["splitOffsets"]
        h=hebrew[key(v)]
        if v["hebrewPartCount"]!=h["partCount"]:
            raise ValueError("incorrect Hebrew count")
        if status=="aligned":
            if (not h["referenceParity"] or h["anomaly"] or len(offsets) not in (1,2)
                or len(offsets)+1!=h["partCount"] or (v.get("partitionConfidence"),v.get("partitionMethod"))
                not in {("high","manual_review"),("medium","model_review")}):
                raise ValueError("unapproved alignment")
            parts_for(v["text"],offsets)
        elif status in {"not_applicable","unresolved"}:
            if offsets or "partitionConfidence" in v or "partitionMethod" in v:
                raise ValueError("non-aligned row with alignment metadata")
            if status=="not_applicable" and (h["partCount"]!=1 or not h["referenceParity"] or h["anomaly"]):
                raise ValueError("unverified unsplit row")
        else:
            raise ValueError("unknown status")

def enrich(original,hebrew,overrides,source,model_review):
    rows=original["verses"]
    model=LexicalModel(((" ".join(hebrew[key(v)]["parts"]),v["text"])
                       for v in rows if hebrew[key(v)]["referenceParity"]),
                       language={"rv1909":"es","porbr2018":"pt-BR"}.get(original["editionId"],"en"))
    result=[]; proposals={}; stats=Counter(); by_book=defaultdict(Counter)
    by_accent=defaultdict(Counter); by_method=Counter(); confidence=Counter(); seen=set(); reviewed=Counter(); strata=defaultdict(Counter)
    for old in rows:
        k=key(old); h=hebrew[k]; v=dict(old)
        status="unresolved"; offsets=[]
        if h["referenceParity"] and not h["anomaly"] and h["partCount"]==1:
            status="not_applicable"
        elif h["referenceParity"] and not h["anomaly"] and h["partCount"] in (2,3):
            proposal=propose(v["text"],h["parts"],model)
            if proposal:
                proposals[k]=proposal
            if k in model_review:
                item=model_review[k]
                expected=item[original["editionId"]]
                outcome=("not_contiguous" if expected is None else
                         "no_proposal" if not proposal else
                         "exact" if proposal["offsets"]==expected else "different")
                reviewed[outcome]+=1
                strata[item["stratum"]][outcome]+=1
                if expected is not None:
                    if len(expected)+1!=h["partCount"]:
                        raise ValueError("model review part count "+k)
                    parts_for(v["text"],expected)
                    offsets=expected
                    status="aligned"
                    v.update(partitionConfidence="medium",partitionMethod="model_review")
            if k in overrides:
                o=overrides[k]; seen.add(k)
                if (o["textSha256"]!=digest(v["text"].encode("utf-8"))
                    or o["hebrewSha256"]!=digest(json_bytes(h["parts"]))
                    or not o.get("reason") or not o.get("reviewer")):
                    raise ValueError("stale/unattributed override "+k)
                offsets=o["splitOffsets"]
                if len(offsets)+1!=h["partCount"]:
                    raise ValueError("override part count "+k)
                parts_for(v["text"],offsets)
                status="aligned"
                v.update(partitionConfidence="high",partitionMethod="manual_review")
        v.update(splitOffsets=offsets,partitionStatus=status,hebrewPartCount=h["partCount"])
        result.append(v); stats[status]+=1
        by_book[v["book"]][status]+=1
        for accent in h["accents"]:
            by_accent[accent][status]+=1
        by_method[v.get("partitionMethod","none")]+=1
        confidence[v.get("partitionConfidence","none")]+=1
    if seen!=set(overrides):
        raise ValueError("unused overrides "+str(sorted(set(overrides)-seen)))
    if sum(reviewed.values())!=len(model_review):
        raise ValueError("model review fixture missing or no longer source-matched")
    candidate=dict(original,version=2,schemaVersion=2,verses=result,
                   partitionAlgorithmVersion=ALGORITHM,partitionSource=source)
    validate(original,candidate,hebrew)
    eligible=sum(h["partCount"] in (2,3) for h in hebrew.values())
    report={"total":len(rows),"statuses":dict(stats),"byBook":dict(by_book),
            "byAccent":dict(by_accent),"byMethod":dict(by_method),
            "confidence":{level:confidence[level] for level in ("high","medium","low")},
            "gameEligible":confidence["high"],
            "proposals":len(proposals),"splitCoverage":stats["aligned"]/eligible if eligible else None,
            "semanticReview":{"approvedOverrides":len(seen),"modelReviewed":sum(reviewed.values()),
                              "modelReviewOutcomes":dict(reviewed),"byStratum":dict(strata),"independentSampleReviewed":0,
                              "releaseReady":False}}
    return candidate,proposals,report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--v1-dir",type=Path,default=ROOT/"build")
    p.add_argument("--out",type=Path,default=ROOT/"partition-candidate")
    p.add_argument("--app-reference",type=Path)
    p.add_argument("--reference-zip",type=Path)
    args=p.parse_args()
    if args.out.resolve()==args.v1_dir.resolve() or args.v1_dir.resolve() in args.out.resolve().parents:
        raise ValueError("candidate must stay outside v1/Pages build")
    cfg=read_json(ROOT/"config/release.json")
    bcfg=read_json(ROOT/"config/bsb-release.json")
    target=args.app_reference or get_archive(APP_REF_URL,ROOT/".cache/app-reference.jsonl")
    wlc=args.reference_zip or get_archive(REF_URL,ROOT/".cache/oshb-v2.2.zip")
    if digest(target.read_bytes())!=cfg["approvedAppReferenceSha256"] or digest(wlc.read_bytes())!=cfg["approvedReferenceSha256"]:
        raise ValueError("reference hash mismatch")
    hebrew=compare_sources(reference_rows(target),licensed_rows(wlc))
    source={"targetCommit":"de8f8068857c766ae035b870f148229c059ad5de",
            "targetSha256":cfg["approvedAppReferenceSha256"],
            "wlcRelease":"v.2.2","wlcSha256":cfg["approvedReferenceSha256"],
            "referenceParity":"bible-rag-to-wlc; direct app accent parity pending"}
    model_review=read_json(ROOT/"config/partition-model-review.json")
    if (model_review["algorithm"]!=ALGORITHM or model_review["referenceSha256"]!=source["targetSha256"]
        or model_review["licensedReferenceSha256"]!=source["wlcSha256"]):
        raise ValueError("stale model review references")
    overrides=read_json(ROOT/"config/partition-overrides.json")
    if set(overrides)!={"jps1917","bsb"}:
        raise ValueError("unexpected override edition")
    args.out.mkdir(parents=True,exist_ok=True)
    report={"hebrew":{"partCounts":dict(Counter(str(v["partCount"]) for v in hebrew.values())),
                      "referenceParity":sum(v["referenceParity"] for v in hebrew.values()),
                      "exactTextParity":sum(v["exactTextParity"] for v in hebrew.values()),
                      "parityReasons":dict(Counter(v["parityReason"] for v in hebrew.values())),
                      "byBook":dict(Counter(k.split(".")[0] for k,v in hebrew.items() if v["referenceParity"])),
                      "anomalies":dict(Counter(v["anomaly"] or "none" for v in hebrew.values())),
                      "byAccent":dict(Counter(a for v in hebrew.values() for a in v["accents"])),
                      "directAppAccentParityVerified":False},
            "editions":{},"releaseReady":False}
    review={"hebrew":hebrew,"editions":{},"overrides":overrides}
    catalog=read_json(args.v1_dir/"manifest.json")
    catalog["versions"]=[]
    catalog["releaseReady"]=False
    for edition,sha in [("jps1917",cfg["approvedPackageSha256"]),("bsb",bcfg["approvedPackageSha256"])]:
        original=load_v1(args.v1_dir/edition/"v1/tanakh.json.gz",sha,edition)
        if model_review["packageSha256"][edition]!=sha:
            raise ValueError("stale model review edition")
        candidate,proposals,stats=enrich(original,hebrew,overrides[edition],source,model_review["rows"])
        dest=args.out/edition/"v2/tanakh.json.gz"
        dest.parent.mkdir(parents=True,exist_ok=True)
        raw=json_bytes(candidate); data=gzip.compress(raw,compresslevel=9,mtime=0)
        dest.write_bytes(data)
        stats.update(sha256=digest(data),sizeBytes=len(data),uncompressedSizeBytes=len(raw))
        base=next(e for e in catalog["editions"] if e["id"]==edition)
        catalog["versions"].append(dict(base,version=2,schemaVersion=2,downloadPath=f"{edition}/v2/tanakh.json.gz",
            sha256=stats["sha256"],sizeBytes=stats["sizeBytes"],uncompressedSizeBytes=stats["uncompressedSizeBytes"],
            supportsPartitioning=True,partitionAlgorithmVersion=ALGORITHM,partitionCoverage=stats["splitCoverage"],
            gameEligible=stats["gameEligible"],releaseReady=False))
        report["editions"][edition]=stats
        review["editions"][edition]={"verses":candidate["verses"],"proposals":proposals}
    (args.out/"candidate-manifest.json").write_bytes(json_bytes(catalog))
    shutil.copyfile(ROOT/"viewer/index.html",args.out/"viewer.html")
    (args.out/"report.json").write_bytes(json_bytes(report))
    (args.out/"review.json").write_bytes(json_bytes(review))
    print(json.dumps({"hebrew":{k:v for k,v in report["hebrew"].items() if k!="byBook"},"editions":{k:{a:b for a,b in v.items() if a not in ("byBook","byAccent")} for k,v in report["editions"].items()},"releaseReady":False},ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
