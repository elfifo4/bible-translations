#!/usr/bin/env python3
"""Rebuild, independently audit and stage exactly the approved BDL v1."""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path
from build import ROOT,APP_REF_URL,digest,get_archive,json_bytes
from bdl_source import SOURCE_URL,SOURCE_SHA
from bdl_attribution import CREDITS_PATH,DISPLAY_LICENSE,notice
from validate_bdl import require,utf16

def read(p):return json.loads(p.read_bytes())
def run(name,*args):
    subprocess.run([sys.executable,str(ROOT/"scripts"/name),*map(str,args)],check=True)
def flag_keys(result):
    keys=["|".join(x[k] for k in ("ref","neighbor","type","direction")) for x in result["flags"]]
    require(len(keys)==len(set(keys))==result["flagCount"],"duplicate diagnostic flag")
    return set(keys)
def depth(value):
    if isinstance(value,dict):return 1+max(map(depth,value.values()),default=0)
    if isinstance(value,list):return 1+max(map(depth,value),default=0)
    return 0
def descriptor(data,raw,cfg):
    return {"id":"bdl","name":"Bíblia Desbloqueada Literal","nativeName":"Bíblia Desbloqueada Literal",
            "language":"pt-BR","direction":"ltr","canon":"tanakh","format":"json.gz","version":1,
            "schemaVersion":1,"versification":"bible-rag-hebrew","source":SOURCE_URL,"license":DISPLAY_LICENSE,
            "sourceSha256":SOURCE_SHA,"referenceSha256":cfg["approvedAppReferenceSha256"],
            "downloadPath":"bdl/v1/tanakh.json.gz","sha256":digest(data),"sizeBytes":len(data),
            "uncompressedSizeBytes":len(raw),"chapterCount":929,"verseCount":23202,"supportsPartitioning":False}
def approved(release,checks,spanish,hebrew):
    require(all(release.get(k) is True for k in ("mappingReviewed","licenseReviewed","appInventoryReviewed")),"release approval missing")
    for k,v in checks.items():
        require(release.get(k)==v,"approval digest mismatch "+k)
    for key,result in (("reviewedSpanishFlags",spanish),("reviewedHebrewFlags",hebrew)):
        decisions=release.get(key,{})
        require(flag_keys(result)==set(decisions) and all(isinstance(v,str) and v.strip() for v in decisions.values()),"unreviewed audit flag "+key)
    require((ROOT/release["reviewDocument"]).is_file(),"missing review document")
def immutable_write(path,data):
    require(not path.exists() or path.read_bytes()==data,"refuse immutable overwrite "+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=ROOT/"build")
    p.add_argument("--candidate",type=Path,default=ROOT/"bdl-candidate")
    p.add_argument("--source",type=Path)
    p.add_argument("--hebrew-reference",type=Path)
    p.add_argument("--stage",action="store_true")
    a=p.parse_args()
    require(a.out.resolve()!=a.candidate.resolve() and a.out.resolve() not in a.candidate.resolve().parents,"candidate inside release directory")
    cfg=read(ROOT/"config/release.json")
    release=read(ROOT/"config/bdl-release.json")
    source=a.source or get_archive(SOURCE_URL,ROOT/".cache/por-bdl.usfx.xml")
    he=a.hebrew_reference or get_archive(APP_REF_URL,ROOT/".cache/app-reference.jsonl")
    jps=a.out/"jps1917/v1/tanakh.json.gz"; es=a.out/"rv1909/v1/tanakh.json.gz"
    require(digest(jps.read_bytes())==cfg["approvedPackageSha256"],"JPS reference pin")
    require(digest(es.read_bytes())==read(ROOT/"config/rv1909-release.json")["approvedPackageSha256"],"Spanish comparison pin")
    run("build_bdl.py","--source",source,"--reference",jps,"--out",a.candidate)
    run("validate_bdl.py","--source",source,"--hebrew-reference",he,"--candidate",a.candidate)
    run("audit_bdl_mapping.py","--candidate",a.candidate,"--spanish",es)
    run("audit_bdl_hebrew.py","--candidate",a.candidate,"--hebrew-reference",he)
    data=(a.candidate/"bdl-diagnostic.json.gz").read_bytes()
    raw=gzip.decompress(data);payload=json.loads(raw);credits=notice().encode("utf-8")
    entry=descriptor(data,raw,cfg)
    require(depth(payload)<=8,"app JSON depth limit")
    require(utf16(entry["source"])<=300 and utf16(entry["license"])<=300,"app catalog string caps")
    require(payload["attributionNotice"].encode("utf-8")==credits and payload["source"]==entry["source"],"credits/source mismatch")
    checks={"approvedPackageSha256":digest(data),"approvedSourceSha256":digest(source.read_bytes()),
            "approvedReferenceSha256":digest(he.read_bytes()),"approvedCreditsSha256":digest(credits),
            "approvedSpanishAuditSha256":digest((a.candidate/"semantic-mapping-audit.json").read_bytes()),
            "approvedHebrewAuditSha256":digest((a.candidate/"hebrew-mapping-audit.json").read_bytes())}
    approved(release,checks,read(a.candidate/"semantic-mapping-audit.json"),read(a.candidate/"hebrew-mapping-audit.json"))
    (a.candidate/"candidate-manifest.json").write_bytes(json_bytes({"schemaVersion":1,"editions":[entry]}))
    (a.candidate/"credits.txt").write_bytes(credits)
    if not a.stage:return
    manifest=a.out/"manifest.json";catalog=read(manifest)
    require(catalog["schemaVersion"]==1 and [e["id"] for e in catalog["editions"]]==["jps1917","bsb","rv1909"],"unexpected existing manifest order")
    immutable_write(a.out/entry["downloadPath"],data)
    immutable_write(a.out/CREDITS_PATH,credits)
    catalog["editions"].append(entry)
    manifest.write_bytes(json_bytes(catalog))
    print("BDL v1 staged; approved package SHA-256:",digest(data))
if __name__=="__main__":main()
