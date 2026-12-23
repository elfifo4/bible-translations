#!/usr/bin/env python3
"""Candidate only. Map pinned LSG source against the exact Hebrew inventory."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from build import ROOT, digest, get_archive, json_bytes, ref, sort_ref, USFM
from lsg1910_source import ARCHIVE_URL, SOURCE_SHA, SOURCE_URL, read_lsg
from source_reconstruction import reconstruct

SOURCE_ONLY = {"JOS.21.36", "JOS.21.37", "NEH.7.68"}
JOINS = {"EXO.20.3", "EXO.20.14", "EXO.20.15", "EXO.20.16",
         "DEU.5.7", "DEU.5.18", "DEU.5.19", "DEU.5.20"}
SPLITS = {"1CH.12.4": "Jérémie;", "JOB.34.36": "Car il ajoute"}
def key(row):
    return ref(row["book"], row["chapter"], row["verse"])

def map_rows(source, reference, overrides):
    """Sequence of source pieces is preserved; exceptional clauses are explicit."""
    grouped = {book:[] for book in USFM}
    source_only=[]
    for row in source:
        s,t=row["sourceRef"],row["text"]
        if s in SOURCE_ONLY:
            source_only.append({"sourceRef":s,"text":t,"reason":"Source textual variant with no Hebrew target ID; preserved separately"})
        elif s in JOINS:
            grouped[s.split(".")[0]][-1].append((s,t))
        elif s in SPLITS:
            marker=SPLITS[s]
            if t.count(" "+marker)!=1:raise ValueError("Stale source split "+s)
            left,right=t.split(" "+marker)
            grouped[s.split(".")[0]].extend([[(s,left)],[(s,marker+right)]])
        else:
            grouped[s.split(".")[0]].append([(s,t)])
    out=[]
    for book in USFM:
        targets=sorted((key(v) for v in reference if v["book"]==book),key=sort_ref)
        groups=grouped[book]
        if len(targets)!=len(groups):raise ValueError("Book sequence length mismatch "+book)
        for target,pieces in zip(targets,groups):
            b,c,n=target.split(".")
            refs=[s for s,t in pieces]
            method="sourceJoin" if len(pieces)>1 else "sourceSplit" if refs[0] in SPLITS else "sourceNumberBridge" if refs[0]!=target else "identity"
            out.append({"book":b,"chapter":int(c),"verse":int(n),"sourceRef":refs[0],"sourceRefs":refs,
                        "mappingMethod":method,"text":" ".join(t for s,t in pieces)})
    # Exact source-bound clause transfers identified by the corpus audits.
    by={key(v):v for v in out}
    for o in overrides:
        src,dst=by[o["from"]],by[o["to"]]
        if src["text"]!=o["sourceText"] or dst["text"]!=o["targetText"] or not o["reason"]:
            raise ValueError("Stale or undocumented transfer")
        phrase=o["phrase"]
        if o["edge"]=="end" and src["text"].endswith(" "+phrase):
            src["text"]=src["text"][:-len(phrase)-1]
            dst["text"]=phrase+" "+dst["text"]
            dst["sourceRefs"]=src["sourceRefs"]+dst["sourceRefs"]
        elif o["edge"]=="start" and src["text"].startswith(phrase+" "):
            src["text"]=src["text"][len(phrase)+1:]
            dst["text"]+=" "+phrase
            dst["sourceRefs"]+=src["sourceRefs"]
        else:raise ValueError("Invalid transfer edge")
        dst["sourceRef"]=dst["sourceRefs"][0]
        src["mappingMethod"]=dst["mappingMethod"]="sourceBoundaryTransfer"
    reconstruct(out,{r["sourceRef"]:r for r in source},source_only)
    return out,source_only

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source-zip",type=Path)
    p.add_argument("--v1-dir",type=Path,default=ROOT/"build")
    p.add_argument("--out",type=Path,default=ROOT/"lsg-candidate")
    a=p.parse_args()
    if a.out.resolve()==a.v1_dir.resolve() or a.v1_dir.resolve() in a.out.resolve().parents:raise ValueError("Candidate inside Pages")
    cfg=json.loads((ROOT/"config/release.json").read_bytes())
    jp=(a.v1_dir/"jps1917/v1/tanakh.json.gz").read_bytes()
    if digest(jp)!=cfg["approvedPackageSha256"]:raise ValueError("Reference payload pin")
    archive=a.source_zip or get_archive(ARCHIVE_URL,ROOT/".cache/fraLSG_usfm.zip")
    source,_=read_lsg(archive)
    overrides=json.loads((ROOT/"config/lsg1910-overrides.json").read_bytes())
    if overrides["sourceSha256"]!=SOURCE_SHA:raise ValueError("Override source pin")
    rows,only=map_rows(source,json.loads(gzip.decompress(jp))["verses"],overrides["transfers"])
    raw=json_bytes({"schemaVersion":1,"editionId":"lsg1910","version":1,"source":SOURCE_URL,"sourceSha256":SOURCE_SHA,
                    "versification":"bible-rag-hebrew","sourceOnly":only,"verses":rows})
    data=gzip.compress(raw,compresslevel=9,mtime=0)
    entry={"id":"lsg1910","name":"Louis Segond 1910","nativeName":"Louis Segond 1910","language":"fr","direction":"ltr",
           "canon":"tanakh","format":"json.gz","version":1,"schemaVersion":1,"versification":"bible-rag-hebrew",
           "source":SOURCE_URL,"license":"Public Domain","sourceSha256":SOURCE_SHA,
           "referenceSha256":cfg["approvedAppReferenceSha256"],"downloadPath":"lsg1910/v1/tanakh.json.gz",
           "sha256":digest(data),"sizeBytes":len(data),"uncompressedSizeBytes":len(raw),"chapterCount":929,
           "verseCount":len(rows),"supportsPartitioning":False}
    dest=a.out/entry["downloadPath"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    (a.out/"source-rows.json.gz").write_bytes(gzip.compress(json_bytes(source),mtime=0))
    (a.out/"candidate-manifest.json").write_bytes(json_bytes({"schemaVersion":1,"editions":[entry]}))
    print("Candidate",entry["sha256"],len(rows),len(source),Counter(v["mappingMethod"] for v in rows))
if __name__=="__main__":main()
