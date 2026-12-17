#!/usr/bin/env python3
"""Spanish proposals using licensed Hebrew parity; never writes Pages."""
import gzip, json, shutil
from pathlib import Path
from build import ROOT, digest, json_bytes, get_archive, APP_REF_URL, REF_URL
from build_partitions import enrich, read_json
from partition_hebrew import ALGORITHM, reference_rows, licensed_rows, compare_sources
from rv1909_strong import read_lexemes, audit_mapping, add_strong_evidence
import random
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
    sources={r["sourceRef"]:r for r in json.loads(gzip.decompress((base/"source-rows.json.gz").read_bytes()))["verses"]}
    lexemes=read_lexemes(wlc)
    mapping=audit_mapping(original["verses"],hebrew,lexemes,sources,original["sourceOnly"])
    (base/"strong-mapping-audit.json").write_bytes(json_bytes(mapping))
    print("Mapping lexeme evidence:",json.dumps(mapping["counts"]), "boundary flags:",len(mapping["boundaryFlags"]))
    stats["strongEvidence"]=add_strong_evidence(original["verses"],hebrew,lexemes,sources,proposals,original["sourceOnly"])
    stats["proposals"]=len(proposals)
    # Deterministic diagnostic samples, separate strata. No generated approval.
    eligible=sorted(proposals)
    sample=random.Random(19091217).sample(eligible,min(100,len(eligible)))
    by_book={}
    for k in eligible:by_book.setdefault(k.split(".")[0],k)
    selected=set(sample)|set(by_book.values())|set(k for k in eligible if hebrew[k]["partCount"]==3) 
    rows={f'{v["book"]}.{v["chapter"]}.{v["verse"]}':v for v in original["verses"]}
    sample_data={"random":sample,"perBook":list(by_book.values()),"threePartCount":sum(hebrew[k]["partCount"]==3 for k in selected),"rows":{k:{"hebrew":hebrew[k]["parts"],"text":rows[k]["text"],"proposal":proposals[k]} for k in sorted(selected)}}
    (base/"semantic-sample.json").write_bytes(json_bytes(sample_data))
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
