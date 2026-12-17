"""Independent edition-specific lexical proposal model. Never approves its own output."""
import math
import re
from collections import Counter, defaultdict
from itertools import combinations

EN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
HE = re.compile(r"[א-ת]+")
# Small original starter anchors; corpus association supplies broader evidence.
ANCHORS = {"אלהים": {"god"}, "יהוה": {"lord", "yahweh"},
           "משה": {"moses"}, "אברהם": {"abraham"}, "ישראל": {"israel"},
           "ירושלם": {"jerusalem"}, "דוד": {"david"}, "מצרים": {"egypt"},
           "אור": {"light"}, "חשך": {"darkness"}, "מים": {"water", "waters"},
           "ארץ": {"earth", "land"}, "שמים": {"heaven", "heavens", "sky"},
           "ברא": {"created", "create"}, "בראשית": {"beginning"},
           "אחד": {"one"}, "שנים": {"two"}, "שלש": {"three"}}
LINKS = {"and","but","for","then","when","because","yet","so","that","therefore","if","whereas"}
STOP = {"the","a","an","of","and","to","in","for","with","he","she","it","is","was","that","his","her","their","they","be","as","on","by"}

def he_tokens(text):
    import unicodedata
    return HE.findall("".join(c for c in unicodedata.normalize("NFD",text)
                              if not unicodedata.combining(c)))

def en_tokens(text):
    return [m.group().lower() for m in EN.finditer(text)]

ES_ANCHORS = {"אלהים":{"dios"},"יהוה":{"jehová","señor"},"משה":{"moisés"},"אברהם":{"abraham"},
              "ישראל":{"israel"},"ירושלם":{"jerusalem","jerusalén"},"דוד":{"david"},"מצרים":{"egipto"},
              "אור":{"luz"},"חשך":{"tinieblas","oscuridad"},"מים":{"agua","aguas"},"ארץ":{"tierra"},
              "שמים":{"cielos","cielo"},"ברא":{"crió","creó"},"בראשית":{"principio"},
              "אחד":{"uno","una"},"שנים":{"dos"},"שלש":{"tres"}}
ES_STOP = set("el la los las un una unos unas de del y e a á al en con por para que se su sus él ella ello ellos ellas os me te le les lo como es era".split())
ES_LINKS = set("y e mas pero porque pues cuando entonces si aunque sino empero así por tanto".split())
PT_ANCHORS = {"אלהים":{"deus"},"יהוה":{"senhor","jeová","javé"},"משה":{"moisés"},
              "אברהם":{"abraão"},"ישראל":{"israel"},"ירושלם":{"jerusalém"},"דוד":{"davi"},"מצרים":{"egito"},
              "אור":{"luz"},"חשך":{"trevas","escuridão"},"מים":{"água","águas"},"ארץ":{"terra"},
              "שמים":{"céu","céus"},"ברא":{"criou","criar"},"בראשית":{"princípio"},
              "אחד":{"um","uma"},"שנים":{"dois","duas"},"שלש":{"três"}}
PT_STOP = set("o a os as um uma uns umas de do da dos das em no na nos nas ao aos à às pelo pela pelos pelas e ou que se seu sua seus suas ele ela eles elas me te lhe lhes eu tu nós vós com por para é era são".split())
PT_LINKS = set("e mas porém porque pois quando então se embora contudo portanto assim todavia enquanto".split())
PT_BOUND = set("de do da dos das em no na nos nas ao aos à às pelo pela pelos pelas com por para sem sob entre até desde".split())
PROFILES = {"en": (ANCHORS, STOP, LINKS), "es": (ES_ANCHORS, ES_STOP, ES_LINKS), "pt-BR": (PT_ANCHORS, PT_STOP, PT_LINKS)}
class LexicalModel:
    def __init__(self, pairs, language="en"):
        anchors, stop, self.links = PROFILES[language]
        self.language = language
        self.h, self.e = Counter(), Counter()
        self.co = defaultdict(Counter)
        self.n = 0
        for hebrew, english in pairs:
            h = set(he_tokens(hebrew))
            e = set(en_tokens(english)) - stop
            if not h or not e:
                continue
            self.n += 1
            self.h.update(h)
            self.e.update(e)
            for w in h:
                self.co[w].update(e)
        # Keep top association candidates per Hebrew word, suppress hapax noise.
        self.lex = {}
        for h, counts in self.co.items():
            weights = {}
            for e, n in counts.items():
                if n >= 3 and self.e[e] >= 3:
                    pmi = math.log(n * self.n / (self.h[h] * self.e[e]))
                    if pmi > 1:
                        weights[e] = min(4.0,pmi) * n/(n+5)
            weights.update({e: 4.0 for e in anchors.get(h,())})
            self.lex[h] = dict(sorted(weights.items(),key=lambda x:(-x[1],x[0]))[:16])
        for h, es in anchors.items():
            self.lex.setdefault(h,{}).update({e:4.0 for e in es})
        self.co.clear()

    def weights(self, h, e):
        variants = [h]
        # Conservative prefix variants; lower weight, not stemming as ground truth.
        for i in range(1,min(3,len(h)-1)):
            if h[i-1] in "ובכלמהש":
                variants.append(h[i:])
            else:
                break
        return max((self.lex.get(v,{}).get(e,0)/(1+0.5*i)
                    for i,v in enumerate(variants)), default=0)

def utf16(text):
    return len(text.encode("utf-16-le"))//2

def offset_index(text, offset):
    if type(offset) is not int or offset <= 0:
        raise ValueError("invalid UTF-16 offset")
    count = 0
    for i,c in enumerate(text):
        if count == offset:
            return i
        count += 2 if ord(c)>0xffff else 1
    raise ValueError("offset outside text or inside surrogate pair")

def parts_for(text, offsets):
    import unicodedata
    if len(offsets)>2 or list(offsets)!=sorted(set(offsets)):
        raise ValueError("invalid split count/order")
    indexes=[offset_index(text,o) for o in offsets]
    for i in indexes:
        # Split before exactly one ASCII space. Reject punctuation-only parts,
        # whitespace runs, and marks/format controls adjacent to boundary.
        if text[i]!=" " or i+1>=len(text) or text[i-1].isspace() or text[i+1].isspace():
            raise ValueError("not a single-space boundary")
        if any(unicodedata.category(c)[0] in {"M","C"} for c in (text[i-1],text[i+1])):
            raise ValueError("unsafe grapheme boundary")
    bounds=[0]+indexes+[len(text)]
    parts=[text[a:b] for a,b in zip(bounds,bounds[1:])]
    if not all(any(c.isalnum() for c in p) for p in parts) or "".join(parts)!=text:
        raise ValueError("empty segment or reconstruction failure")
    return parts

def propose(text, hebrew_parts, model):
    """Rank continuous boundaries by lexical segment evidence + weak clause hints.
    Top proposal is diagnostic only; no confidence probability or auto approval."""
    k=len(hebrew_parts)
    if k not in (2,3):
        return None
    matches=list(EN.finditer(text))
    if len(matches)<k:
        return None
    tokens=[m.group().lower() for m in matches]
    hsets=[set(he_tokens(p)) for p in hebrew_parts]
    weights=[[max((model.weights(h,e) for h in hs),default=0) for e in tokens]
             for hs in hsets]
    if not all(any(row) for row in weights):
        return None
    # Each candidate begins after the prior word and punctuation, before next word.
    candidates=[]
    for j in range(1,len(matches)):
        i=matches[j].start()-1
        if getattr(model,"language","en")=="es" and i>=1 and text[i] in "¿¡":
            i-=1
        if i<1 or text[i]!=" ":
            continue
        offset=utf16(text[:i])
        try:
            parts_for(text,[offset])
        except ValueError:
            continue
        if getattr(model,"language","en")=="pt-BR" and tokens[j-1] in PT_BOUND:
            continue  # avoid stranding a contracted preposition or article-like preposition
        punct=text[i-1] in ",;:.!?—"
        hint=(0.5 if punct else 0)+(0.2 if tokens[j] in getattr(model,"links",LINKS) else 0)
        candidates.append((j,offset,hint))
    if len(candidates)<k-1:
        return None
    # Bound combinatorial costs for exceptional long verses; abstain instead of truncating.
    if len(candidates)>180:
        return None
    pref=[[0.0] for _ in weights]
    for p,row in zip(pref,weights):
        for w in row:
            p.append(p[-1]+w)
    ranked=[]
    for chosen in combinations(candidates,k-1):
        bounds=[0]+[c[0] for c in chosen]+[len(tokens)]
        evidence=[pref[i][b]-pref[i][a] for i,(a,b) in enumerate(zip(bounds,bounds[1:]))]
        if min(evidence)<=0:
            continue
        # Penalize out-of-segment lexical evidence; normalize by token count.
        score=sum(evidence)+sum(c[2] for c in chosen)
        for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
            score-=0.35*sum(pref[j][b]-pref[j][a] for j in range(k) if j!=i)
        ranked.append((score,[c[1] for c in chosen]))
    if not ranked:
        return None
    ranked.sort(key=lambda item:(-item[0],item[1]))
    best=ranked[0]
    return {"offsets":best[1],"score":round(best[0],4),
            "margin":round(best[0]-ranked[1][0],4) if len(ranked)>1 else None,
            "method":"corpus_lexical_clause_proposal"}
