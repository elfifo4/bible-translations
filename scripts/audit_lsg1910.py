"""Whole-corpus Strong-tag diagnostic, using distinct lemmas (not repeated function-word tags).

The eBible tags are imperfect. Flags are review prompts, not proof of mistranslation.
"""
from collections import Counter
from build import sort_ref
from build_lsg1910 import key
from source_reconstruction import reconstruct

def similarity(a,b):
    return 2*len(a&b)/(len(a)+len(b)) if a and b else 0

def audit(rows, source, only, lexemes, matched_reference):
    spans=reconstruct(rows,{r["sourceRef"]:r for r in source},only)
    codes={k:set(c for word in lexemes[wlc]["codes"] for c in word)
           for k,wlc in matched_reference.items() if wlc in lexemes}
    ids=[key(v) for v in rows]
    flags=[]; counts=Counter()
    for i,k in enumerate(ids):
        own=codes.get(k,set())
        actual=set(c for sp in spans[k] for c in sp["ids"])
        if not actual or not own:
            counts["noEvidence"]+=1
            continue
        counts["compared"]+=1
        same=similarity(actual,own)
        neighbors=[(similarity(actual,codes.get(n,set())),n) for n in ids[max(i-3,0):i+4] if n!=k and n.split(".")[0]==k.split(".")[0]]
        best,neighbor=max(neighbors,default=(0,None))
        # Relative score and direct overlap: robust to the noisy annotation.
        if same<.18:counts["lowOverlap"]+=1
        if best>.60 and best-same>.30 and same<.35:
            flags.append({"ref":k,"neighbor":neighbor,"own":round(same,3),"neighborScore":round(best,3),"reason":"neighborBetter"})
        # Edge tags often repeat, so require distinct neighbor-exclusive lexemes.
        for j,edge,direction in ((i-1,spans[k][:6],"prev"),(i+1,list(reversed(spans[k][-6:])),"next")):
            if not 0<=j<len(ids) or ids[j].split(".")[0]!=k.split(".")[0]:continue
            adjacent=codes.get(ids[j],set()); exclusive=set()
            for sp in edge:
                tagged=set(sp["ids"])
                if tagged and tagged<=adjacent-own:exclusive.update(tagged)
                else:break
            if len(exclusive)>=3:
                flags.append({"ref":k,"neighbor":ids[j],"direction":direction,"reason":"boundary","exclusiveLexemes":sorted(exclusive)})
    counts["flags"]=len(flags)
    return {"method":"Distinct Strong-code overlap and neighbor/edge diagnostics; not automatic mapping","counts":dict(counts),"flags":flags}

# Use French elision, contractions, diacritics and hyphens for evidence only.
# Never normalize the actual scripture payload beyond source whitespace.
import re
import unicodedata
from audit_bdl_hebrew import audit as held_out_audit
FRENCH_STOP = set("au aux du des les une dans sur sous pour par avec sans chez comme mais donc que qui quoi dont lequel laquelle lesquels lesquelles cet cette ces son ses leur leurs nous vous ils elles cela ceci celui celle tout tous toute toutes est sont était étaient sera furent fait faire avoir été être avait avaient alors ainsi aussi car quand plus très encore même ne pas ni non oui entre vers puis après avant".split())
def french_tokens(text):
    folded="".join(c for c in unicodedata.normalize("NFD",text.casefold()) if not unicodedata.combining(c))
    return [x for x in re.findall(r"[a-z]+|[0-9]+",folded) if len(x)>=3 and x not in FRENCH_STOP]
def audit_hebrew(payload,hebrew):
    result=held_out_audit(payload,hebrew,tokenize=french_tokens)
    result["method"] += "; French elision/hyphen tokenization and French stopwords"
    return result
