#!/usr/bin/env python3
"""Spanish proposals using licensed Hebrew parity; never writes Pages."""
import gzip, json, shutil
from pathlib import Path
from build import ROOT, digest, json_bytes, get_archive, APP_REF_URL, REF_URL
from build_partitions import enrich, read_json
from partition_hebrew import ALGORITHM, reference_rows, licensed_rows, compare_sources
def main():
    base=ROOT/"edition-candidate"
    audit=read_json(base/"audit.json")
    if not audit["structurallyComplete"]:
        print("Full partition candidate blocked by incomplete verse mapping; see edition-candidate/audit.json")
        return
    cfg=read_json(ROOT/"config/release.json")
    target=get_archive(APP_REF_URL,ROOT/".cache/app-reference.jsonl")
    wlc=get_archive(REF_URL,ROOT/".cache/oshb-v2.2.zip")
    if digest(target.read_bytes())!=cfg["approvedAppReferenceSha256"] or digest(wlc.read_bytes())!=cfg["approvedReferenceSha256"]:
        raise ValueError("reference hash mismatch")
    hebrew=compare_sources(reference_rows(target),licensed_rows(wlc))
    data=(base/"rv1909/v1/tanakh.json.gz").read_bytes()
    if digest(data)!=audit["packageSha256"]:
        raise ValueError("candidate digest mismatch")
    original=json.loads(gzip.decompress(data))
    source={"targetSha256":cfg["approvedAppReferenceSha256"],"wlcSha256":cfg["approvedReferenceSha256"],
            "referenceParity":"bible-rag-to-wlc; direct app accent parity pending; Spanish numbering not approved"}
    candidate,proposals,stats=enrich(original,hebrew,{},source,{})
    out=ROOT/"partition-candidate"; dest=out/"rv1909/v2/tanakh.json.gz"; dest.parent.mkdir(parents=True,exist_ok=True)
    raw=json_bytes(candidate); compressed=gzip.compress(raw,compresslevel=9,mtime=0); dest.write_bytes(compressed)
    stats.update(sha256=digest(compressed),sizeBytes=len(compressed),uncompressedSizeBytes=len(raw),releaseReady=False)
    review=read_json(out/"review.json"); review["editions"]["rv1909"]={"verses":candidate["verses"],"proposals":proposals}
    review["overrides"]["rv1909"]={}
    (out/"review.json").write_bytes(json_bytes(review))
    report=read_json(out/"report.json"); report["editions"]["rv1909"]=stats; (out/"report.json").write_bytes(json_bytes(report))
    print(json.dumps({k:v for k,v in stats.items() if k not in ("byBook","byAccent")},ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
