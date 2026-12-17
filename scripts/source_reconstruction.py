"""Exact ordered source-text reconstruction for split/join combinations.
No text is rewritten. A source may contribute to several target rows in order.
"""
from collections import defaultdict
from build import ref,sort_ref

def reconstruct(rows,sources,source_only=()):
    cursors=defaultdict(int)
    result={}
    for row in sorted(rows,key=lambda r:sort_ref(ref(r["book"],r["chapter"],r["verse"]))):
        key=ref(row["book"],row["chapter"],row["verse"])
        text=row["text"];pos=0;spans=[]
        for i,s in enumerate(row["sourceRefs"]):
            if i:
                if pos>=len(text) or text[pos]!=" ":raise ValueError("missing join separator "+key)
                pos+=1
            original=sources[s]["text"];start=cursors[s]
            if start and start<len(original):
                if original[start]!=" ":raise ValueError("source split inside token "+s)
                start+=1
            remaining=original[start:];target=text[pos:]
            if not remaining or not target:raise ValueError("duplicate or empty source contribution "+s)
            if i<len(row["sourceRefs"])-1:
                if not target.startswith(remaining+" "):raise ValueError("non-final source contribution not exact "+key)
                length=len(remaining)
            else:
                if not remaining.startswith(target) or (len(target)<len(remaining) and remaining[len(target)]!=" "):
                    raise ValueError("last source contribution not exact "+key)
                length=len(target)
            end=start+length
            spans.extend({"start":x["start"]-start+pos,"end":x["end"]-start+pos,"ids":x["ids"]}
                         for x in sources[s].get("strongSpans",[]) if start<=x["start"] and x["end"]<=end)
            cursors[s]=end;pos+=length
        if pos!=len(text):raise ValueError("unconsumed target text "+key)
        result[key]=spans
    for row in source_only:
        s=row["sourceRef"]
        if cursors[s] or row["text"]!=sources[s]["text"]:raise ValueError("bad source-only "+s)
        cursors[s]=len(row["text"])
    for s,r in sources.items():
        if cursors[s]!=len(r["text"]):raise ValueError("lost source text "+s)
    return result
