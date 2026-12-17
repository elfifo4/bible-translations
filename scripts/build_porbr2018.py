#!/usr/bin/env python3
"""Candidate-only Portuguese import, provenance, diagnostics and partition proposals."""
import gzip, json, random, subprocess, sys
from pathlib import Path
from build import ROOT, digest, json_bytes, get_archive, APP_REF_URL, REF_URL, sort_ref
from build_partitions import enrich, read_json, key
from partition_hebrew import reference_rows, licensed_rows, compare_sources
from source_reconstruction import reconstruct

def main():
    base=ROOT/"edition-candidate"/"porbr2018-work"
    subprocess.run([sys.executable,str(ROOT/"scripts/build_edition.py"),"--config",str(ROOT/"config/porbr2018.json"),"--out",str(base)],check=True)
    audit=read_json(base/"audit.json")
    raw=(base/"porbr2018/v1/tanakh.json.gz").read_bytes()
    original=json.loads(gzip.decompress(raw))
    if digest(raw)!=audit["packageSha256"]:
        raise ValueError("candidate digest mismatch")
    source_data=json.loads(gzip.decompress((base/"source-rows.json.gz").read_bytes()))
    rows={v["sourceRef"]:v for v in source_data["verses"]}
    titles=source_data["superscriptions"]
    jps=json.loads(gzip.decompress((ROOT/"build/jps1917/v1/tanakh.json.gz").read_bytes()))
    # Exception packet uses public Portuguese and public-domain JPS, never private Hebrew.
    suspect=set(audit["missing"])|set(audit["unusedSuperscriptions"])
    suspect.update(v["sourceRef"] for v in audit["issues"])
    chapters={k.rsplit(".",1)[0] for k in suspect}
    packet={"issues":audit["issues"],"missing":audit["missing"],"unusedSuperscriptions":audit["unusedSuperscriptions"],
            "sourceRows":[v for k,v in rows.items() if k.rsplit(".",1)[0] in chapters],
            "titles":{k:v for k,v in titles.items() if k.rsplit(".",1)[0] in chapters},
            "englishReference":[v for v in jps["verses"] if key(v).rsplit(".",1)[0] in chapters]}
    (base/"mapping-exceptions.json").write_bytes(json_bytes(packet))
    print("PT_EXCEPTION_SUMMARY",json.dumps({k:packet[k] for k in ("issues","missing","unusedSuperscriptions")},ensure_ascii=False))
    if audit["issues"] or audit["unusedSuperscriptions"]:
        print("Mapping exceptions still need review; no reconstruction or partition diagnostic.")
        return
    # Superscriptions precede the source verse; reconstruction must include both.
    combined={k:dict(v,text=(titles[k]+" "+v["text"]) if k in titles else v["text"]) for k,v in rows.items()}
    reconstruct(original["verses"],combined,original["sourceOnly"])
    cfg=read_json(ROOT/"config/release.json")
    target=get_archive(APP_REF_URL,ROOT/".cache/app-reference.jsonl")
    wlc=get_archive(REF_URL,ROOT/".cache/oshb-v2.2.zip")
    if digest(target.read_bytes())!=cfg["approvedAppReferenceSha256"] or digest(wlc.read_bytes())!=cfg["approvedReferenceSha256"]:
        raise ValueError("reference hash mismatch")
    hebrew=compare_sources(reference_rows(target),licensed_rows(wlc))
    if not audit["structurallyComplete"]:
        # No schema-v2 payload is emitted: full inventory is a hard requirement.
        # Run diagnostic proposals for all available, source-matched verses.
        from partition_alignment import LexicalModel, propose, parts_for
        from collections import Counter
        available={key(v):v for v in original["verses"]}
        missing=set(hebrew)-set(available)
        if missing!=set(audit["missing"]) or set(available)-set(hebrew):
            raise ValueError("unexpected missing/extra inventory")
        model=LexicalModel(((" ".join(hebrew[k]["parts"]),v["text"]) for k,v in available.items() if hebrew[k]["referenceParity"]),language="pt-BR")
        proposals={}; counts=Counter(); books={}
        for k,v in available.items():
            h=hebrew[k]
            b=books.setdefault(v["book"],Counter())
            if h["referenceParity"] and not h["anomaly"] and h["partCount"] in (2,3):
                p=propose(v["text"],h["parts"],model)
                if p:
                    parts_for(v["text"],p["offsets"])
                    proposals[k]=p
                    counts["proposed"]+=1; b["proposed"]+=1
                    continue
            counts["abstained"]+=1; b["abstained"]+=1
        ids=sorted(proposals)
        sample=random.Random(20181217).sample(ids,min(100,len(ids)))
        per_book={}
        for k in ids: per_book.setdefault(k.split(".")[0],k)
        targeted=set(per_book.values())|{k for k in ids if hebrew[k]["partCount"]==3}
        report={"mapped":len(available),"missing":sorted(missing),"exactSourceReconstruction":True,
                "counts":dict(counts),"byBook":books,"approved":0,"releaseReady":False,
                "knownSourceDefects":["1SA.21.1 absent from source","DEU.5.14 source ends in como, missing comparison word"],
                "independentReview":0}
        (base/"partial-partition-report.json").write_bytes(json_bytes(report))
        (base/"partial-partition-proposals.json").write_bytes(json_bytes(proposals))
        (base/"semantic-sample.json").write_bytes(json_bytes({"random":sample,"targeted":sorted(targeted),"rows":{k:{"hebrew":hebrew[k]["parts"],"text":available[k]["text"],"proposal":proposals[k]} for k in sorted(set(sample)|targeted)}}))
        # Diagnostic-only rows: missing IDs stay absent, never fabricated as scripture.
        out=ROOT/"partition-candidate"
        review=read_json(out/"review.json")
        review["editions"]["porbr2018"]={"diagnosticOnly":True,"missingIds":sorted(missing),
            "verses":[dict(v,partitionStatus="unresolved",splitOffsets=[],hebrewPartCount=hebrew[key(v)]["partCount"]) for v in original["verses"]],"proposals":proposals}
        (out/"review.json").write_bytes(json_bytes(review))
        print("PT_PARTIAL_REPORT",json.dumps({k:v for k,v in report.items() if k!="byBook"},ensure_ascii=False))
        return
    candidate,proposals,stats=enrich(original,hebrew,{},{"targetSha256":cfg["approvedAppReferenceSha256"],"wlcSha256":cfg["approvedReferenceSha256"],"referenceParity":"licensed WLC; Portuguese mapping review pending"},{})
    out=ROOT/"partition-candidate"
    dest=out/"porbr2018/v2/tanakh.json.gz"
    dest.parent.mkdir(parents=True,exist_ok=True)
    expanded=json_bytes(candidate)
    data=gzip.compress(expanded,compresslevel=9,mtime=0)
    dest.write_bytes(data)
    stats.update(sha256=digest(data),sizeBytes=len(data),uncompressedSizeBytes=len(expanded),releaseReady=False)
    review=read_json(out/"review.json")
    review["editions"]["porbr2018"]={"verses":candidate["verses"],"proposals":proposals}
    review["overrides"]["porbr2018"]={}
    (out/"review.json").write_bytes(json_bytes(review))
    report=read_json(out/"report.json")
    report["editions"]["porbr2018"]=stats
    (out/"report.json").write_bytes(json_bytes(report))
    ids=sorted(proposals)
    sample=random.Random(20181217).sample(ids,min(100,len(ids)))
    per_book={}
    for k in ids: per_book.setdefault(k.split(".")[0],k)
    targeted=set(per_book.values())|{k for k in ids if hebrew[k]["partCount"]==3}
    vr={key(v):v for v in original["verses"]}
    (base/"semantic-sample.json").write_bytes(json_bytes({"random":sample,"targeted":sorted(targeted),"rows":{k:{"hebrew":hebrew[k]["parts"],"text":vr[k]["text"],"proposal":proposals[k]} for k in sorted(set(sample)|targeted)}}))
    print("PT_PARTITION_REPORT",json.dumps({k:v for k,v in stats.items() if k not in ("byBook","byAccent")},ensure_ascii=False))

if __name__=="__main__":
    main()
