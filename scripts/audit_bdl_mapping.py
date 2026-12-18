#!/usr/bin/env python3
"""BDL semantic mapping diagnostics with an independent published Spanish bridge.

Cognate/character similarity is heuristic, never a correctness claim. Scores
compare Portuguese against approved RV1909 same/adjacent Hebrew IDs and identify
potential row and boundary transfers. Review flags directly against Hebrew.
No Hebrew text is written to output.
"""
import argparse
import gzip
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from build import ROOT,digest,json_bytes,ref,sort_ref

STOP=set("a o os as um uma umas uns de do dos da das e em no na nos nas ao aos à às por para com que se seu sua seus suas ele ela eles elas eu tu me te vos lhe lhes este esta estes estas isso isto esse essa esses essas mais como era foi ser são são el la los las un una unos unas y en al del con su sus él ella ellos ellas les le lo como es fue son hay por para que se".split())
def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD",text.lower()) if not unicodedata.combining(c))
def tokens(text):
    return [x for x in re.findall("[a-z]+|[0-9]+",fold(text)) if len(x)>=3 and x not in STOP]
def features(text):
    # Prefixes and trigrams allow cognates across Portuguese and Spanish.
    counts=Counter()
    for word in tokens(text):
        if len(word)>=4:
            counts.update("g:"+word[i:i+3] for i in range(len(word)-2))
        counts["w:"+word]+=2
        if len(word)>=5:
            counts["p:"+word[:4]]+=1
    return counts
def weighted(f,idf):
    d={k:(1+math.log(n))*idf.get(k,1.0) for k,n in f.items()}
    norm=math.sqrt(sum(x*x for x in d.values()))
    return {k:v/norm for k,v in d.items()} if norm else {}
def cosine(a,b):
    if len(a)>len(b):a,b=b,a
    return sum(v*b.get(k,0) for k,v in a.items())
def key(v):return ref(v["book"],v["chapter"],v["verse"])
def boundary_pieces(text):
    # Only test explicit clause punctuation; no arbitrary relocation of words.
    parts=re.split(r"(?<=[.!?;:])\s+(?=[\w'\"])",text)
    if len(parts)<2:return []
    return [("previous",parts[0]," ".join(parts[1:])),("next",parts[-1]," ".join(parts[:-1]))]
def audit(pt,es):
    a,b={key(v):v for v in pt["verses"]},{key(v):v for v in es["verses"]}
    if set(a)!=set(b) or len(a)!=23202:raise ValueError("reference ID mismatch")
    keys=sorted(a,key=sort_ref)
    af,bf={k:features(a[k]["text"]) for k in keys},{k:features(b[k]["text"]) for k in keys}
    df=Counter()
    for fs in [af,bf]:
        for f in fs.values():df.update(f.keys())
    idf={k:math.log((2*len(keys)+1)/(n+1))+1 for k,n in df.items()}
    av,bv={k:weighted(f,idf) for k,f in af.items()},{k:weighted(f,idf) for k,f in bf.items()}
    flags=[]; shifted=Counter(); same_scores=[]; by_method=Counter()
    for i,k in enumerate(keys):
        own=cosine(av[k],bv[k]);same_scores.append(own)
        for j,dir in [(i-1,"previous"),(i+1,"next")]:
            if not (0<=j<len(keys)) or keys[j].split(".")[0]!=k.split(".")[0]:continue
            n=keys[j]; adjacent=cosine(av[k],bv[n])
            if adjacent>=.18 and adjacent-own>=.10 and own<.15:
                flags.append({"ref":k,"neighbor":n,"type":"verse","direction":dir,"own":round(own,4),"adjacent":round(adjacent,4)})
            for direction,clause,remainder in boundary_pieces(a[k]["text"]):
                if direction!=dir or len(tokens(clause))<3 or len(tokens(remainder))<3:continue
                cv=weighted(features(clause),idf); rv=weighted(features(remainder),idf)
                cs=cosine(cv,bv[k]);cn=cosine(cv,bv[n]);rs=cosine(rv,bv[k])
                if cn>=.20 and cn-cs>=.12 and rs>=.12:
                    flags.append({"ref":k,"neighbor":n,"type":"clause","direction":dir,
                                  "own":round(cs,4),"adjacent":round(cn,4),"remainingOwn":round(rs,4)})
        by_method[a[k]["mappingMethod"]]+=1
        if a[k]["mappingMethod"]!="identity":shifted[k.rsplit(".",1)[0]]+=1
    return {"method":"Portuguese/Spanish IDF-weighted word/prefix/character trigram similarity; heuristic adjacent verse and punctuation-boundary diagnostics",
            "verses":len(keys),"nonIdentityChapters":len(shifted),"byMappingMethod":dict(by_method),
            "shiftedChapterCounts":dict(shifted),"flags":flags,"flagCount":len(flags),
            "meanSameVerseScore":round(sum(same_scores)/len(same_scores),4)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--spanish",type=Path,required=True)
    args=p.parse_args()
    pt=(args.candidate/"bdl-diagnostic.json.gz").read_bytes();es=args.spanish.read_bytes()
    cfg=json.loads((ROOT/"config/rv1909-release.json").read_bytes())
    if digest(es)!=cfg["approvedPackageSha256"]:raise ValueError("Spanish comparison pin mismatch")
    result=audit(json.loads(gzip.decompress(pt)),json.loads(gzip.decompress(es)))
    result.update(packageSha256=digest(pt),comparisonSha256=digest(es))
    (args.candidate/"semantic-mapping-audit.json").write_bytes(json_bytes(result))
    print(json.dumps({k:v for k,v in result.items() if k not in ("flags","shiftedChapterCounts")},indent=2))
if __name__=="__main__":main()
