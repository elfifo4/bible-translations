"""Pinned RV1909 USFM parser and provisional source-specific versification.
No assertion of independent semantic approval; never publishes.
"""
import re
import zipfile
from collections import defaultdict
from build import ref, sort_ref

SOURCE_SHA = "25da82e20aafba5a1c4e7bc3ab4805e098a72fcbe2ded4c05dc17539c9e7dfc1"
EMPTY = set("NUM.12.16 NUM.29.40 1SA.23.29 2SA.20.26 2CH.33.25 JOB.35.16 JOB.38.39 JOB.38.40 JOB.38.41 JOB.40.20 JOB.40.21 JOB.40.22 JOB.40.23 JOB.40.24 HOS.11.12 JON.1.17".split())
EXTRA = {"JOS.21.36", "JOS.21.37", "NEH.7.68"}
WORD = re.compile(r"\\\+?w\s+([^\\|]+)(?:\|([^\\]*))?\\\+?w\*")
def read_rv1909(archive, expected_books):
    rows=[]
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not name.lower().endswith((".usfm", ".sfm")):
                continue
            t=z.read(name).decode("utf-8-sig")
            m=re.search(r"(?m)^\\id\s+(\S+)",t)
            if not m or m[1] not in expected_books:
                continue
            book=m[1]
            chapter=None
            for line in t.splitlines():
                if m:=re.match(r"\\c\s+(\d+)",line):
                    chapter=int(m[1])
                elif m:=re.match(r"\\v\s+(\d+)(?:\s+(.*))?$",line):
                    raw=m[2] or ""
                    codes=re.findall(r"\bH\d{4,5}\b",raw)
                    text=WORD.sub(lambda x:x[1],raw)
                    text=re.sub(r"\\add\*", "", text)
                    text=re.sub(r"\\add\s+", "", text)
                    if "\\" in text: raise ValueError("unsupported verse markup: "+line[:100])
                    key=ref(book,chapter,int(m[1]))
                    clean=" ".join(text.split())
                    spans=[]; pos=0
                    for word in WORD.finditer(raw):
                        phrase=" ".join(word[1].split())
                        start=clean.find(phrase,pos)
                        if start<0: raise ValueError("cannot recover source span "+key)
                        pos=start+len(phrase)
                        ids=[int(x[1:]) for x in re.findall(r"\bH\d{4,5}\b",word[2] or "")]
                        if ids:spans.append({"start":start,"end":pos,"ids":ids})
                    rows.append({"sourceRef":key,"target":key,"mappingMethod":"identity","text":clean,"strongs":codes,"strongSpans":spans})
                elif line and not re.match(r"\\(?:id|h|toc1|toc2|mt1|p)(?:\s|$)",line):
                    raise ValueError("unsupported source line: "+line[:100])
    if len(rows)!=23145 or {r["sourceRef"] for r in rows if not r["text"]}!=EMPTY:
        raise ValueError("unexpected RV1909 marker inventory")
    return rows, {}

def split_at(text, starts):
    pieces=[]
    for start in starts:
        if text.count(start)!=1: raise ValueError("ambiguous split marker: "+start)
        i=text.index(start)
        pieces.append(text[:i].rstrip())
        text=text[i:]
        # Next marker must be found in the remaining suffix.
    pieces.append(text)
    if not all(pieces): raise ValueError("empty split")
    return pieces

def provisional_overrides(rows, reference):
    bridge=defaultdict(list)
    for v in reference["verses"]:
        for s in v["sourceRefs"]:
            bridge[s].append(ref(v["book"],v["chapter"],v["verse"]))
    result={}
    def setrow(s,t,targets,parts=None,join=False):
        parts=parts if parts is not None else [t]
        if len(targets)!=len(parts): raise ValueError("split length "+s)
        result[s]={"sourceText":t,"reason":"Pinned RV1909 provisional versification; independent review required",
                   "segments":[{"target":k,"text":p,"join":join} for k,p in zip(targets,parts)]}
    for row in rows:
        s,t=row["sourceRef"],row["text"]
        b,c,n=s.split("."); c=int(c);n=int(n)
        if s in EMPTY or s in EXTRA:
            result[s]={"sourceText":t,"reason":"Empty source marker" if s in EMPTY else "Source-only numbering variant","segments":[]}
            continue
        targets=sorted(bridge[s],key=sort_ref)
        parts=None
        if b=="PSA" and len(targets)>1:
            if s=="PSA.56.1":
                parts=split_at(t,["TEN misericordia"])
            elif s=="PSA.54.1":
                starts=["cuando vinieron","OH Dios"]
            elif len(targets)==3:
                starts=["cuando",t.split(". ",1)[1].split(" ",1)[0]]
            else:
                # Titles end at the first sentence boundary (including punctuation).
                starts=[]
                a,sep,d=t.partition(". ")
                if not sep: raise ValueError("missing Psalm title separator "+s)
                parts=[a+".",d]
            if parts is None:
                # Preserve the comma before 'cuando' and title punctuation.
                a,sep,d=t.partition(". ")
                if s=="PSA.54.1":
                    i=t.index("OH Dios")
                    a=t[:i].rstrip();d=t[i:]
                i=a.index("cuando")
                parts=[a[:i].rstrip(),a[i:],d]
                if s!="PSA.54.1": parts[1]+="."
        elif s=="JDG.14.19":
            setrow(s,t,["JDG.14.18"],join=True)
            continue
        elif s=="JDG.14.20":
            targets=["JDG.14.19","JDG.14.20"];parts=split_at(t,["Y la mujer de Samsón"])
        elif s=="1CH.1.30":
            targets=["1CH.1.30","1CH.1.31"];parts=split_at(t,["Jetur"])
            # A comma separates the source's verse segments; keep it with the preceding text.
        elif s in {"1CH.1.31","1CH.1.32"}:
            setrow(s,t,["1CH.1.32"],join=True)
            continue
        elif s in {"EXO.1.8","2SA.2.31","2CH.18.13","2CH.30.18"}:
            marker={"EXO.1.8":"el cual dijo","2SA.2.31":"Tomaron luego","2CH.18.13":"Y vino al rey","2CH.30.18":"todo aquel"}[s]
            targets=[s,f"{b}.{c}.{n+1}"];parts=split_at(t,[marker])
        elif s in {"EXO.1.9","2SA.2.32","2CH.18.14","2CH.30.19"}:
            setrow(s,t,[s],join=True)
            continue
        elif s in {"1SA.10.26","1SA.17.56","2KI.4.31","1CH.29.10"}:
            marker={"1SA.10.26":"Y Saúl también","1SA.17.56":"Y el rey dijo","2KI.4.31":"Y Giezi había","1CH.29.10":"y bendijo"}[s]
            targets=[f"{b}.{c}.{n-1}",s];parts=split_at(t,[marker])
            setrow(s,t,targets,parts)
            result[s]["segments"][0]["join"]=True
            continue
        elif s=="1CH.21.4":
            targets=["1CH.21.4","1CH.21.5"];parts=split_at(t,["y dió la cuenta"])
            # The source comma stays with its source clause (no punctuation rewriting).
        elif s=="1CH.21.5":
            setrow(s,t,["1CH.21.5"],join=True)
            continue
        elif s=="1CH.21.16":
            setrow(s,t,["1CH.21.15"],join=True)
            continue
        elif b=="1CH" and c==21 and 17<=n<30:
            targets=[f"1CH.21.{n-1}"]
        elif s=="1CH.21.30":
            targets=["1CH.21.29","1CH.21.30"];parts=split_at(t,["Mas David"])
        elif s=="1SA.20.42":
            parts=split_at(t,["Y él se levantó"])
        elif s=="1CH.12.4":
            parts=split_at(t,["y Jeremías"])
        elif b=="NUM" and c==13:
            if n==1:targets=["NUM.12.16"]
            elif n==33:targets=["NUM.13.32","NUM.13.33"];parts=split_at(t,["También vimos"])
            else:targets=[f"NUM.13.{n-1}"]
        elif b=="NUM" and c==30:
            targets=[s] if n<16 else ["NUM.30.16","NUM.30.17"]
            if n==16:parts=split_at(t,["Estas son las ordenanzas"])
        elif b=="1SA" and c==24:
            if n==1:targets=["1SA.23.29"]
            elif n==22:targets=["1SA.24.21","1SA.24.22"];parts=split_at(t,["Entonces David juró"])
            else:targets=[f"1SA.24.{n-1}"]
        elif s=="2SA.20.25":
            targets=["2SA.20.25","2SA.20.26"];parts=split_at(t,["é Ira"])
        elif b=="2CH" and c==33 and n>=10:
            if n==10:targets=["2CH.33.10","2CH.33.11"];parts=split_at(t,["por lo cual"])
            else:targets=[f"2CH.33.{n+1}"]
        elif s=="JOB.35.15":
            targets=["JOB.35.15","JOB.35.16"];parts=split_at(t,["por eso Job"])
        elif b=="JOB" and c==39:
            if n<=3:targets=[f"JOB.38.{n+38}"]
            elif n<30:targets=[f"JOB.39.{n-3}"]
            else:
                targets=[f"JOB.39.{i}" for i in range(27,31)]+[f"JOB.40.{i}" for i in range(1,6)]
                parts=split_at(t,["Ella habita","Desde allí","Sus pollos","A más de eso","¿Es sabiduría","Y respondió Job","He aquí que yo","Una vez hablé"])
        elif b=="JOB" and c==40:
            targets=[f"JOB.40.{n+5}"]
        elif b=="HOS" and c==12:
            targets=[s] if n<14 else ["HOS.12.14","HOS.12.15"]
            if n==14:parts=split_at(t,["Enojado ha Ephraim"])
        elif b=="JON" and c==2:
            targets=[s] if n<10 else ["JON.2.10","JON.2.11"]
            if n==10:parts=split_at(t,["Y mandó Jehová"])
        elif b=="1KI" and c==22 and n>=43:
            targets=[s] if n<53 else ["1KI.22.53","1KI.22.54"]
            if n==53:parts=split_at(t,["Porque sirvió"])
        if parts is not None or targets!=sorted(bridge[s],key=sort_ref):
            setrow(s,t,targets,parts)
    # A source sequence may join into one Hebrew verse, but never duplicate text.
    target_sources=defaultdict(list)
    for r in rows:
        s=r["sourceRef"]
        if s in result:
            for p in result[s]["segments"]:target_sources[p["target"]].append(s)
        else:
            for k in bridge[s]:target_sources[k].append(s)
    row_by={r["sourceRef"]:r for r in rows}
    for k,ss in target_sources.items():
        if len(ss)>1:
            # All later contributors must be explicitly joined or part of a reviewed
            # single-target numbering bridge. Preserve the first source's split.
            ss=sorted(ss,key=sort_ref)
            for s in ss[1:]:
                existing=next((p for p in result.get(s,{}).get("segments",[]) if p["target"]==k),None)
                if existing and existing.get("join"):continue
                if bridge[s]!=[k]:raise ValueError("unexpected collision "+k)
                setrow(s,row_by[s]["text"],[k],join=True)
    return result
