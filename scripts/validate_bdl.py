#!/usr/bin/env python3
"""Independently validate BDL candidate bytes, provenance and Hebrew inventory.

This checks data integrity and the specific editorial restoration. It does not
claim that all provisional semantic mappings or attribution UI are approved.
"""
import argparse
import gzip
import json
import re
from pathlib import Path
from build import ROOT,digest,ref,json_bytes
from bdl_source import read_bdl,SOURCE_SHA
from partition_hebrew import reference_rows
from source_reconstruction import reconstruct
from bdl_attribution import notice

def require(condition, message):
    if not condition:
        raise ValueError(message)

def key(row):
    return ref(row["book"],row["chapter"],row["verse"])

def utf16(text):
    return len(text.encode("utf-16-le"))//2

def hebrew_words(text):
    # Preserve letters and word boundaries. Ignore vocalization, cantillation
    # and verse punctuation only for the approved parallel-heading comparison.
    return " ".join(re.findall(r"[א-ת]+", re.sub(r"[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]", "", text)))

def validate(data,rows,titles,metadata,hebrew,review):
    require(data["schemaVersion"]==1 and data["editionId"]=="bdl" and data["version"]==1
            and data["versification"]=="bible-rag-hebrew" and data["sourceSha256"]==SOURCE_SHA,
            "candidate identity")
    require(data["license"]=="CC BY-SA 4.0","data license")
    verses=data["verses"]
    indexed={key(v):v for v in verses}
    require(len(verses)==len(indexed)==len(hebrew)==23202 and indexed.keys()==hebrew.keys(),"Hebrew ID set")
    require(len({(v["book"],v["chapter"]) for v in verses})==929
            and len({v["book"] for v in verses})==39,"book/chapter inventory")
    require(data["sourceMetadata"]=={**metadata,"superscriptions":titles},"source metadata mismatch")
    sources={v["sourceRef"]:{"text":" ".join(filter(None,[titles.get(v["sourceRef"]),v["text"]]))} for v in rows}
    require(len(sources)==len(rows)==23145,"source inventory")
    for v in verses:
        require(v["text"].strip() and utf16(v["text"])<=4000,"verse text length "+key(v))
        ss=v["sourceRefs"]
        require(0<len(ss)<=16 and ss[0]==v["sourceRef"] and len(ss)==len(set(ss))
                and all(s in sources and utf16(s)<=32 for s in ss),"source references "+key(v))
        require(utf16(v["mappingMethod"])<=64,"mapping method length "+key(v))
    expected=review["editorialRestorations"]
    require(len(expected)==1 and expected[0]["target"]=="PSA.49.1"
            and expected[0]["donorSourceRef"]=="PSA.47.1","restoration approval")
    r=expected[0]
    target,donor=r["target"],r["donorTarget"]
    target_row=indexed[target]
    provenance={**r,"type":"parallelSuperscription","sourceSha256":SOURCE_SHA}
    require(data["editorialRestorations"]==[provenance]
            and target_row.get("editorialRestoration")==provenance
            and target_row["mappingMethod"]=="editorialParallelRestoration"
            and target_row["sourceRefs"]==[r["donorSourceRef"]],"restoration provenance")
    require(target not in titles and target_row["text"]==titles[r["donorSourceRef"]]
            ==r["expectedText"]==indexed[donor]["text"],"restoration donor text")
    require(hebrew_words(hebrew[target])==hebrew_words(hebrew[donor])
            ==hebrew_words(hebrew["PSA.85.1"])==r["hebrewText"],"Hebrew headings differ")
    originals=[v for v in verses if key(v)!=target]
    require(all("editorialRestoration" not in v and v["mappingMethod"]!="editorialParallelRestoration"
                for v in originals),"unexpected additional restoration")
    require(indexed["PSA.49.2"]["sourceRefs"]==["PSA.49.1"]
            and indexed["PSA.49.2"]["text"]==sources["PSA.49.1"]["text"],"original Psalm 49 opening changed")
    only=data["sourceOnly"]
    require(len(only)==3 and {v["sourceRef"] for v in only}=={"JOS.21.36","JOS.21.37","NEH.7.68"},"source-only inventory")
    reconstruct(originals,sources,only)
    for row in only:
        require(utf16(row["text"])<=4000 and row["reason"] and utf16(row["reason"])<=256,"source-only limits")
    original_notice=json.loads((ROOT/"docs/BDL_OFFICIAL_SOURCE_AUDIT.json").read_bytes())
    require(data["attribution"]==original_notice and len(original_notice["contributors"])==371
            and len(original_notice["checkingEntity"])==51,"attribution inventory")
    require(data["attributionNotice"]==notice(),"complete attribution notice mismatch")
    return {"targetVerses":len(verses),"books":39,"chapters":929,"sourceRowsReconstructed":len(sources),
            "editorialRestorationCount":1,"sourceOnly":3,"hebrewHeadingEquality":True,"appVerseFieldCapsPassed":True,
            "maxVerseUtf16":max(utf16(v["text"]) for v in verses),"releaseReady":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--hebrew-reference",type=Path,required=True)
    p.add_argument("--candidate",type=Path,required=True)
    a=p.parse_args()
    cfg=json.loads((ROOT/"config/release.json").read_bytes())
    require(digest(a.source.read_bytes())==SOURCE_SHA,"source pin")
    require(digest(a.hebrew_reference.read_bytes())==cfg["approvedAppReferenceSha256"],"Hebrew reference pin")
    hebrew=reference_rows(a.hebrew_reference)
    rows,titles,metadata=read_bdl(a.source,{k.split(".")[0] for k in hebrew})
    review=json.loads((ROOT/"config/bdl-overrides.json").read_bytes())
    require(review["sourceSha256"]==SOURCE_SHA,"review source pin")
    packed=(a.candidate/"bdl-diagnostic.json.gz").read_bytes()
    raw=gzip.decompress(packed)
    require(len(packed)<=4*1024*1024 and len(raw)<=16*1024*1024,"app payload size cap")
    data=json.loads(raw)
    result=validate(data,rows,titles,metadata,hebrew,review)
    result.update(packageSha256=digest(packed),sizeBytes=len(packed),uncompressedSizeBytes=len(raw),
        referenceSha256=cfg["approvedAppReferenceSha256"],sourceSha256=SOURCE_SHA)
    (a.candidate/"validation.json").write_bytes(json_bytes(result))
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
