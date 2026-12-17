"""Source-specific Strong evidence for verse mapping and partition proposals.
No private text is emitted. Scores are diagnostic, not review/approval.
"""
import re, zipfile, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from itertools import combinations
from build import BOOK_MAP, ref, sort_ref
from partition_hebrew import tag, wlc_text, partition, boundary_signature
from partition_alignment import utf16, parts_for
from source_reconstruction import reconstruct

def word_codes(word):
    result=[]
    for token in re.split(r"[/\s]+",word.get("lemma","")):
        m=re.fullmatch(r"(?:strong:)?H?0*(\d{1,5})[a-z]?",token)
        if m:result.append(int(m[1]))
    return result

def read_lexemes(path):
    out={}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not re.search(r"(?:^|/)wlc/[^/]+\.xml$",name,re.I):continue
            root=ET.fromstring(z.read(name))
            for node in root.iter():
                if tag(node)!="verse" or not node.get("osisID"):continue
                ids=node.get("osisID").split()
                if len(ids)!=1:continue
                b,c,n=ids[0].split("."); key=ref(BOOK_MAP[b],int(c),int(n))
                words=[w for w in node if tag(w)=="w"]
                out[key]={"codes":[word_codes(w) for w in words],"body":wlc_text(node)}
    return out

def source_spans(row,sources):
    # Recover exact substrings of each original source row, with no guessing.
    text=row["text"]; pos=0; out=[]
    for source in row["sourceRefs"]:
        r=sources[source]; raw=r["text"]
        # For split rows, the row is one contiguous source substring.
        if len(row["sourceRefs"])==1:
            if raw.count(text)!=1 and raw!=text:return []
            start=raw.index(text); end=start+len(text)
            return [{"start":s["start"]-start,"end":s["end"]-start,"ids":s["ids"]}
                    for s in r["strongSpans"] if start<=s["start"] and s["end"]<=end]
        if not text.startswith(raw,pos):return []
        out.extend({"start":s["start"]+pos,"end":s["end"]+pos,"ids":s["ids"]} for s in r["strongSpans"])
        pos+=len(raw)+1
    return out if pos==len(text)+1 else []

def overlap(a,b):
    common=sum((a&b).values())
    return 2*common/(sum(a.values())+sum(b.values())) if a and b else 0

def audit_mapping(rows,hebrew,lexemes,sources,source_only=()):
    """Check every row against independent Hebrew lexeme evidence; detect better neighboring IDs."""
    index=defaultdict(list)
    for k in sorted(lexemes,key=sort_ref):index[k.split(".")[0]].append(k)
    positions={k:i for keys in index.values() for i,k in enumerate(keys)}
    counters={k:Counter(c for word in r["codes"] for c in word) for k,r in lexemes.items()}
    result=[]; counts=Counter()
    span_map=reconstruct(rows,sources,source_only)
    boundary_flags=[]
    for row in rows:
        k=ref(row["book"],row["chapter"],row["verse"]); h=hebrew[k]
        # Only boundary-parity match is established; same-ID fallback is explicit.
        wlc=h["wlcRef"] or k
        spans=span_map[k]
        actual=Counter(c for s in spans for c in s["ids"])
        if wlc not in counters or not actual:
            counts["noEvidence"]+=1;result.append({"ref":k,"reason":"noEvidence"});continue
        score=overlap(actual,counters[wlc]);keys=index[row["book"]];i=positions[wlc]
        alternatives=[(overlap(actual,counters[x]),x) for x in keys[max(0,i-3):i+4] if x!=wlc]
        best,other=max(alternatives,default=(0,None))
        counts["compared"]+=1
        counts["parityMatched" if h["referenceParity"] else "fallback"]+=1
        if score<0.4 or (best>score+0.18 and best>0.5):
            counts["flagged"]+=1
            result.append({"ref":k,"wlcRef":wlc,"score":round(score,3),"neighbor":other,"neighborScore":round(best,3),"parity":h["referenceParity"],"reason":"lowOverlap" if score<0.4 else "neighborBetter"})
        else:counts["notFlagged"]+=1
        # Detect partial-clause transfer even when whole-verse overlap is high.
        # Only compare independently parity-matched adjacent Hebrew IDs.
        if h["referenceParity"] and len(spans)>=4:
            for direction,adj,edge in (("prev",i-1,spans[:4]),("next",i+1,spans[-4:])):
                if not 0<=adj<len(keys):continue
                neighbor=counters[keys[adj]]
                seq=edge if direction=="prev" else list(reversed(edge))
                exclusive=[]
                for sp in seq:
                    ids=set(sp["ids"])
                    if ids and all(code in neighbor and code not in counters[wlc] for code in ids):
                        exclusive.extend(sorted(ids))
                    else:break
                if len(exclusive)>=2:
                    boundary_flags.append({"ref":k,"neighbor":keys[adj],"direction":direction,"exclusiveLexemes":exclusive})
    return {"counts":dict(counts),"flags":result,"boundaryFlags":boundary_flags,"independentHumanReview":False}

def group_lexemes(h, entry, book):
    if not h["referenceParity"] or h["anomaly"] or not entry or not entry["body"]:return None
    p=partition(entry["body"],book)
    if p["parts"]!=h["parts"]:return None
    counts=[len(re.findall(r"[א-ת]+",boundary_signature(part))) for part in p["parts"]]
    if sum(counts)!=len(entry["codes"]):return None
    groups=[];i=0
    for count in counts:
        groups.append(Counter(c for word in entry["codes"][i:i+count] for c in word));i+=count
    return groups if all(groups) else None

def strong_proposal(text, spans, groups):
    if not spans or not groups or len(groups) not in (2,3):return None
    candidates=[]
    for i,ch in enumerate(text):
        if ch!=" " or any(s["start"]<i<s["end"] for s in spans):continue
        offset=utf16(text[:i])
        try:parts_for(text,[offset])
        except ValueError:continue
        candidates.append((i,offset))
    if len(candidates)>180:return None
    # Each annotated phrase is assigned to a single part; count direct lexical matches.
    ranked=[]
    for chosen in combinations(candidates,len(groups)-1):
        cuts=[0]+[p[0] for p in chosen]+[len(text)]
        score=0;matches=[]
        for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
            actual=Counter(code for s in spans if a<=s["start"]<b for code in s["ids"])
            good=sum((actual & groups[j]).values())
            wrong=sum(sum((actual & other).values()) for k,other in enumerate(groups) if k!=j)
            matches.append(good);score+=good-0.4*wrong
        if min(matches)>0:
            # Tie-break at punctuation; not the primary evidence.
            score+=sum(0.1 for i,_ in chosen if text[i-1] in ",;:.!?")
            # Do not orphan articles, prepositions or conjunctions in the preceding segment.
            for i,_ in chosen:
                last=text[:i].split()[-1].casefold()
                if last in {"y","e","o","u","a","á","de","del","por","para","sobre","con","en","sin","que","el","la","los","las","un","una","al"}:
                    score-=0.45
            ranked.append((score,[p[1] for p in chosen],matches))
    if not ranked:return None
    ranked.sort(key=lambda x:(-x[0],x[1]))
    best=ranked[0]
    return {"offsets":best[1],"score":round(best[0],3),"margin":round(best[0]-ranked[1][0],3) if len(ranked)>1 else None,
            "method":"strong_lexeme_proposal","matchedLexemesByPart":best[2]}

def add_strong_evidence(rows,hebrew,lexemes,sources,proposals,source_only=()):
    stats=Counter()
    span_map=reconstruct(rows,sources,source_only)
    for row in rows:
        k=ref(row["book"],row["chapter"],row["verse"]);h=hebrew[k]
        groups=group_lexemes(h,lexemes.get(h["wlcRef"]),row["book"])
        p=strong_proposal(row["text"],span_map[k],groups)
        if not p:continue
        stats["strongProposals"]+=1
        lexical=proposals.get(k)
        if lexical:
            stats["both"]+=1
            if lexical["offsets"]==p["offsets"]:stats["agree"]+=1
        # Do not prefer an ambiguous strong candidate over existing evidence.
        if p["margin"] is None or p["margin"]>0:
            if lexical:p["lexicalProposal"]=lexical
            proposals[k]=p
            stats["strongPreferred"]+=1
    return dict(stats)
