#!/usr/bin/env python3
"""Fail-closed RV1909 v1 validation and optional publication staging.

Run candidate build first. Never modifies a published file or stages v2.
Approval is digest-bound and requires an exact reviewed flag set.
"""
import argparse
import gzip
import json
import shutil
from collections import defaultdict
from pathlib import Path
from build import ROOT,digest,json_bytes,ref,sort_ref,get_archive,APP_REF_URL,REF_URL
from partition_hebrew import reference_rows,licensed_rows,compare_sources
from rv1909_strong import read_lexemes,audit_mapping
from rv1909_source import EMPTY,EXTRA,SOURCE_SHA

def read(path):
    return json.loads(path.read_bytes())
def key(v):
    return ref(v["book"],v["chapter"],v["verse"])
def require(cond,msg):
    if not cond:raise ValueError(msg)
def utf16(s):
    return len(s.encode("utf-16-le"))//2
def validate_candidate(payload,source_rows,expected):
    require(payload["schemaVersion"]==1 and payload["editionId"]=="rv1909" and payload["version"]==1 and payload["versification"]=="bible-rag-hebrew","identity/schema")
    require(payload["sourceSha256"]==SOURCE_SHA,"source pin")
    rows=payload["verses"]
    ids=[key(v) for v in rows]
    require(len(ids)==len(set(ids))==23202 and set(ids)==expected,"exact Hebrew ID set")
    require(len({x.rsplit(".",1)[0] for x in ids})==929 and len({x.split(".")[0] for x in ids})==39,"chapter/book inventory")
    src={r["sourceRef"]:r["text"] for r in source_rows}
    require(len(src)==len(source_rows)==23145,"source inventory")
    require({k for k,v in src.items() if not v}==EMPTY,"empty marker inventory")
    reconstructed=defaultdict(list)
    for v in sorted(rows,key=lambda r:sort_ref(key(r))):
        text=v["text"]; ss=v["sourceRefs"]
        require(isinstance(text,str) and text.strip() and utf16(text)<=4000,"text length "+key(v))
        require(0<len(ss)<=16 and ss[0]==v["sourceRef"] and len(set(ss))==len(ss),"source refs "+key(v))
        require(all(s in src and src[s] and utf16(s)<=32 for s in ss),"unknown source "+key(v))
        require(utf16(v["mappingMethod"])<=64,"method length")
        if len(ss)==1:reconstructed[ss[0]].append(text)
        else:
            require(" ".join(src[s] for s in ss)==text,"join changed text "+key(v))
            for s in ss:reconstructed[s].append(src[s])
    only=payload["sourceOnly"]
    require(len(only)==3 and {r["sourceRef"] for r in only}==EXTRA,"source-only inventory")
    for r in only:
        s=r["sourceRef"]
        require(r["text"]==src[s] and utf16(r["text"])<=4000 and r["reason"] and utf16(r["reason"])<=256,"source-only text")
        reconstructed[s].append(r["text"])
    require(set(reconstructed)==set(src)-EMPTY,"lost or extra source refs")
    for s,parts in reconstructed.items():
        require(" ".join(parts)==src[s],"source reconstruction failed "+s)
    return {"targetVerses":len(rows),"chapters":929,"books":39,"sourceMarkers":len(src),"nonemptySourceMarkers":len(reconstructed),"emptySourceMarkers":len(EMPTY),"sourceOnly":len(only),"exactSourceReconstruction":True,"appFieldCapsPassed":True}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=Path,default=ROOT/"edition-candidate")
    p.add_argument("--out",type=Path,default=ROOT/"build")
    p.add_argument("--stage",action="store_true",help="stage only after reviewed hashes and exact flags")
    a=p.parse_args()
    base=a.candidate
    entry=read(base/"candidate-manifest.json")["editions"][0]
    path=base/entry["downloadPath"]; data=path.read_bytes(); raw=gzip.decompress(data); payload=json.loads(raw)
    release=read(ROOT/"config/rv1909-release.json");cfg=read(ROOT/"config/release.json")
    require(entry["id"]=="rv1909" and entry["downloadPath"]=="rv1909/v1/tanakh.json.gz" and entry["language"]=="es" and entry["schemaVersion"]==1 and entry["version"]==1 and entry["supportsPartitioning"] is False and entry["canon"]=="tanakh" and entry["format"]=="json.gz" and entry["versification"]=="bible-rag-hebrew","catalog contract")
    require(entry["source"]==payload["source"] and entry["license"]=="Public Domain" and entry["sourceSha256"]==SOURCE_SHA and entry["referenceSha256"]==cfg["approvedAppReferenceSha256"],"provenance contract")
    require(entry["sha256"]==digest(data) and entry["sizeBytes"]==len(data)<=4*1024*1024 and entry["uncompressedSizeBytes"]==len(raw)<=16*1024*1024 and entry["chapterCount"]==929 and entry["verseCount"]==23202,"catalog sizes/counts/hash")
    jp=(a.out/"jps1917/v1/tanakh.json.gz").read_bytes()
    require(digest(jp)==cfg["approvedPackageSha256"],"immutable reference payload")
    expected={key(v) for v in json.loads(gzip.decompress(jp))["verses"]}
    source=json.loads(gzip.decompress((base/"source-rows.json.gz").read_bytes()))["verses"]
    require(digest((base/"source.zip").read_bytes())==SOURCE_SHA,"archive pin")
    result=validate_candidate(payload,source,expected)
    target=get_archive(APP_REF_URL,ROOT/".cache/app-reference.jsonl")
    wlc=get_archive(REF_URL,ROOT/".cache/oshb-v2.2.zip")
    require(digest(target.read_bytes())==cfg["approvedAppReferenceSha256"] and digest(wlc.read_bytes())==cfg["approvedReferenceSha256"],"reference hashes")
    hebrew=compare_sources(reference_rows(target),licensed_rows(wlc))
    mapping=audit_mapping(payload["verses"],hebrew,read_lexemes(wlc),{r["sourceRef"]:r for r in source})
    mapping_bytes=json_bytes(mapping)
    (base/"strong-mapping-audit.json").write_bytes(mapping_bytes)
    flags=sorted(x["ref"] for x in mapping["flags"])
    result.update(sourceSha256=SOURCE_SHA,packageSha256=digest(data),mappingAuditSha256=digest(mapping_bytes),referenceSha256=cfg["approvedAppReferenceSha256"],mappingCounts=mapping["counts"],flagRefs=flags,sizeBytes=len(data),uncompressedSizeBytes=len(raw))
    (base/"v1-validation.json").write_bytes(json_bytes(result))
    print("RV1909 v1 validation:",json.dumps(result,ensure_ascii=False))
    if not a.stage:return
    require(release["mappingReviewed"] is True and release["licenseReviewed"] is True and release["appInventoryReviewed"] is True,"release approval missing")
    for field in ("sourceSha256","packageSha256","mappingAuditSha256","referenceSha256"):
        require(release["approved"+field[0].upper()+field[1:]]==result[field],"release digest mismatch "+field)
    require(sorted(release["reviewedFlags"])==flags and all(release["reviewedFlags"].values()),"unreviewed mapping flags")
    require((ROOT/release["reviewDocument"]).is_file(),"missing review document")
    catalog_path=a.out/"manifest.json";catalog=read(catalog_path)
    require(catalog["schemaVersion"]==1 and [e["id"] for e in catalog["editions"]]==["jps1917","bsb"],"expected immutable English manifest")
    dest=a.out/entry["downloadPath"]
    require(not dest.exists() or dest.read_bytes()==data,"refuse immutable overwrite")
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest)
    catalog["editions"].append(entry)
    catalog_path.write_bytes(json_bytes(catalog))
    print("RV1909 v1 release gates passed; staged only approved gzip.")
if __name__=="__main__":main()
