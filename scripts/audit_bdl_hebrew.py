#!/usr/bin/env python3
"""Held-out Hebrew–Portuguese word association audit.

A verse's entire book is excluded from its training fold. Only identity-mapped
rows train the model; no translations are generated. Neighbor preferences are
diagnostic candidates for direct review, not automatic remapping.
"""
import argparse
import gzip
import json
import math
import re
import unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from build import ROOT,APP_BOOKS,digest,json_bytes,sort_ref
from audit_bdl_mapping import key,tokens,boundary_pieces
from partition_hebrew import reference_rows

def he_tokens(text):
    s="".join(c for c in unicodedata.normalize("NFD",text) if not unicodedata.combining(c))
    return set(re.findall(r"[א-ת]+",s))-{"את","ואת","אל","על","כי","לא","כל","אשר","הוא","היא","הם","הן"}

def learn(he,pt,ids):
    hdf,edf,co=Counter(),Counter(),defaultdict(Counter)
    for k in ids:
        hs,ps=he[k],pt[k]
        hdf.update(hs);edf.update(ps)
        for h in hs:co[h].update(ps)
    N=len(ids)
    lex={}
    for h,counts in co.items():
        weights={}
        for p,n in counts.items():
            if n>=3 and edf[p]>=3:
                pmi=math.log(n*N/(hdf[h]*edf[p]))
                if pmi>1.2:
                    weights[p]=min(4.0,pmi)*n/(n+5)
        if weights:lex[h]=dict(sorted(weights.items(),key=lambda v:(-v[1],v[0]))[:20])
    return lex

def evidence(he,lex):
    weights={}
    for h in he:
        variants=[h]
        for i in range(1,min(len(h)-2,3)):
            if h[i-1] in "ובכלמשה":variants.append(h[i:])
            else:break
        for j,variant in enumerate(variants):
            for p,w in lex.get(variant,{}).items():
                weights[p]=max(weights.get(p,0),w/(1+.5*j))
    return weights

def score(ps,weights):
    return sum(weights.get(p,0) for p in ps)/len(ps) if ps else 0

def audit(payload,hebrew,tokenize=tokens):
    verses={key(v):v for v in payload["verses"]}
    if set(verses)!=set(hebrew):raise ValueError("Hebrew ID mismatch")
    keys=sorted(verses,key=sort_ref)
    he={k:he_tokens(v) for k,v in hebrew.items()}
    pt={k:set(tokenize(v["text"])) for k,v in verses.items()}
    flags=[];sums=[];counts=Counter()
    # Five disjoint book folds; each flagged row and its in-book neighbors are held out.
    for fold in range(5):
        held=set(APP_BOOKS[fold::5]); train=[k for k in keys if k.split(".")[0] not in held and verses[k]["mappingMethod"]=="identity"]
        lex=learn(he,pt,train)
        ev={k:evidence(he[k],lex) for k in keys if k.split(".")[0] in held}
        for i,k in enumerate(keys):
            if k not in ev:continue
            own=score(pt[k],ev[k]);sums.append(own);counts["evaluated"]+=1
            for j,direction in [(i-1,"previous"),(i+1,"next")]:
                if not 0<=j<len(keys):continue
                n=keys[j]
                if n.split(".")[0]!=k.split(".")[0]:continue
                adjacent=score(pt[k],ev[n])
                if adjacent>=.65 and adjacent-own>=.50 and own<.40:
                    flags.append({"ref":k,"neighbor":n,"type":"verse","direction":direction,"own":round(own,4),"adjacent":round(adjacent,4)})
                for d,clause,rest in boundary_pieces(verses[k]["text"]):
                    ps,rs=set(tokenize(clause)),set(tokenize(rest))
                    if d!=direction or len(ps)<3 or len(rs)<3:continue
                    cs=score(ps,ev[k]);cn=score(ps,ev[n]);r=score(rs,ev[k])
                    if cn>=.85 and cn-cs>=.65 and r>=.45:
                        flags.append({"ref":k,"neighbor":n,"type":"clause","direction":d,"own":round(cs,4),"adjacent":round(cn,4),"remainingOwn":round(r,4)})
        del lex,ev
    flags.sort(key=lambda x:(sort_ref(x["ref"]),x["type"],x["direction"]))
    return {"method":"5 book-held-out folds, identity-only training, co-occurrence PMI with conservative Hebrew prefix variants; diagnostic only",
            "verses":len(sums),"meanSameVerseScore":round(sum(sums)/len(sums),4),"flags":flags,"flagCount":len(flags)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=Path,required=True);p.add_argument("--hebrew-reference",type=Path,required=True)
    a=p.parse_args();cfg=json.loads((ROOT/"config/release.json").read_bytes())
    if digest(a.hebrew_reference.read_bytes())!=cfg["approvedAppReferenceSha256"]:raise ValueError("Hebrew pin")
    data=(a.candidate/"bdl-diagnostic.json.gz").read_bytes()
    result=audit(json.loads(gzip.decompress(data)),reference_rows(a.hebrew_reference))
    result.update(packageSha256=digest(data),referenceSha256=cfg["approvedAppReferenceSha256"])
    (a.candidate/"hebrew-mapping-audit.json").write_bytes(json_bytes(result))
    print(json.dumps({k:v for k,v in result.items() if k!="flags"},indent=2))
if __name__=="__main__":main()
