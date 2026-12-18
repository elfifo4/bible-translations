#!/usr/bin/env python3
"""Build a BDL diagnostic outside Pages; never grants release approval."""
import argparse
import gzip
import json
from collections import Counter
from pathlib import Path
from build import ROOT,digest,json_bytes,sort_ref,ref
from build_edition import map_edition
from bdl_source import read_bdl,SOURCE_URL,SOURCE_SHA
from source_reconstruction import reconstruct
from bdl_attribution import notice

def restore_psalm49(mapped, titles, audit, review):
    """Restore exactly the owner-approved parallel heading after source reconstruction.

    Keep original source inventory unchanged; the donor is explicitly a copied
    superscription, not another consumed source segment.
    """
    restorations=review.get("editorialRestorations", [])
    if len(restorations)!=1:
        raise ValueError("expected exactly one authorized restoration")
    r=restorations[0]
    target,donor=r["target"],r["donorSourceRef"]
    if (target,donor,r["donorTarget"])!=("PSA.49.1","PSA.47.1","PSA.47.1"):
        raise ValueError("unexpected restoration references")
    if (audit["missing"]!=[target] or audit["issues"] or audit["unusedSuperscriptions"]
            or target in mapped or target in titles or audit.get("reconstructedSourceCount")!=23145):
        raise ValueError("unexpected upstream gap or incomplete source reconstruction")
    text=titles.get(donor)
    if (not text or text!=r["expectedText"] or mapped.get(donor,{}).get("text")!=text
            or mapped[donor]["sourceRefs"]!=[donor] or not r.get("approvedOn") or not r.get("reason")):
        raise ValueError("restoration donor text or approval mismatch")
    provenance={**r,"type":"parallelSuperscription","sourceSha256":SOURCE_SHA}
    mapped[target]={"book":"PSA","chapter":49,"verse":1,"text":text,
        "sourceRef":donor,"sourceRefs":[donor],"mappingMethod":"editorialParallelRestoration",
        "editorialRestoration":provenance}
    audit.update(upstreamMissing=[target],missing=[],mappedVerseCount=len(mapped),
        editorialRestorations=[provenance])
    return provenance

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--reference",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    pages=(ROOT/"build").resolve()
    if a.out.resolve()==pages or pages in a.out.resolve().parents:
        raise ValueError("candidate must remain outside Pages")
    if digest(a.source.read_bytes())!=SOURCE_SHA:
        raise ValueError("BDL source digest mismatch")
    approv=json.loads((ROOT/"config/release.json").read_text())
    ref_bytes=a.reference.read_bytes()
    if digest(ref_bytes)!=approv["approvedPackageSha256"]:
        raise ValueError("JPS bridge digest mismatch")
    reference=json.loads(gzip.decompress(ref_bytes))
    rows,titles,meta=read_bdl(a.source,{v["book"] for v in reference["verses"]})
    if (len(rows),len(titles),len(meta["footnotes"]),len(meta["interludes"]),len(meta["headings"]),meta["chapterCount"])!=(23145,114,77,70,26,929):
        raise ValueError("unexpected source inventory")
    review=json.loads((ROOT/"config/bdl-overrides.json").read_text())
    if review["sourceSha256"]!=SOURCE_SHA:
        raise ValueError("override hash mismatch")
    mapped,audit,source_only=map_edition(rows,titles,reference,review)
    audit.update(sourceSha256=SOURCE_SHA,referenceSha256=approv["approvedPackageSha256"],reviewedOverrides=0,
                 provisionalOverrides=len(review["overrides"]),releaseReady=False)
    # Legacy importer labels are procedural, not approval.
    for row in mapped.values():
        row["mappingMethod"]=row["mappingMethod"].replace("reviewed","provisional")
    audit["byMappingMethod"]=dict(Counter(v["mappingMethod"] for v in mapped.values()))
    sources={v["sourceRef"]:{"text":(" ".join(filter(None,[titles.get(v["sourceRef"]),v["text"]])))} for v in rows}
    # Partial maps must be visibly blocked; reconstruction is mandatory once all
    # sources are represented, even when a Hebrew target has no source content.
    if not audit["issues"] and not audit["unusedSuperscriptions"]:
        reconstruct(list(mapped.values()),sources,source_only)
        audit["reconstructedSourceCount"]=len(sources)
    else:
        audit["reconstructedSourceCount"]=0
    restoration=restore_psalm49(mapped,titles,audit,review)
    audit["byMappingMethod"]=dict(Counter(v["mappingMethod"] for v in mapped.values()))
    expected={ref(v["book"],v["chapter"],v["verse"]) for v in reference["verses"]}
    if set(mapped)-expected or set(audit["missing"])!=expected-set(mapped):
        raise ValueError("target inventory mismatch")
    audit["structurallyComplete"]=not(audit["missing"] or audit["issues"] or audit["unusedSuperscriptions"])
    audit["sourceMetadataCounts"]={k:len(v) for k,v in meta.items() if isinstance(v,list)}
    a.out.mkdir(parents=True,exist_ok=True)
    attribution=json.loads((ROOT/"docs/BDL_OFFICIAL_SOURCE_AUDIT.json").read_text())
    (a.out/"source-rows.json.gz").write_bytes(gzip.compress(json_bytes({"verses":rows,"superscriptions":titles,**meta}),mtime=0))
    payload={"schemaVersion":1,"editionId":"bdl","version":1,"sourceSha256":SOURCE_SHA,"versification":"bible-rag-hebrew",
             "source":SOURCE_URL,"license":"CC BY-SA 4.0","sourceOnly":source_only,"verses":[mapped[k] for k in sorted(mapped,key=sort_ref)],
             "sourceMetadata":{**meta,"superscriptions":titles},"editorialRestorations":[restoration],"attribution":attribution,"attributionNotice":notice()}
    raw=json_bytes(payload)
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    audit.update(packageSha256=digest(compressed),sizeBytes=len(compressed),uncompressedSizeBytes=len(raw))
    (a.out/"bdl-diagnostic.json.gz").write_bytes(compressed)
    (a.out/"audit.json").write_bytes(json_bytes(audit))
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in audit.items()},indent=2))
if __name__=="__main__":main()
