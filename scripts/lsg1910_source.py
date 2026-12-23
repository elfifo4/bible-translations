"""Strict parser for the pinned public-domain Louis Segond 1910 USFM export."""
import re
import zipfile
from build import USFM, digest, ref, sort_ref

SOURCE_URL = "https://ebible.org/fraLSG/copyright.htm"
ARCHIVE_URL = "https://ebible.org/Scriptures/fraLSG_usfm.zip"
SOURCE_SHA = "8099c448e9595dca7271ac6ec808bd19156b5a31e252bf753293a0e5d4ac1f3e"
WORD = re.compile(r"\\(\+?)w\s+([^\\|]+)(?:\|([^\\]*))?\\\1w\*")
CROSS = re.compile(r"\\x\s+[^\\]*(?:\\(?:xo|xt)\s+[^\\]*)+\\x\*")
STYLE = re.compile(r"\\(?:qs|it|ord)\*|\\(?:qs|it|ord)\s+")
HEAD = re.compile(r"\\(?:id|h|toc[12]|mt[12]|imt[123]|ip|ipi|ie|s1|r|ms[12]|mr)(?:\s|$)")
PAR = re.compile(r"\\(?:q1|p|m|b)(?:\s+|$)")

def verse_text(raw):
    # Drop cross-references but preserve adjacent apostrophes and punctuation.
    raw = CROSS.sub("", raw)
    raw = STYLE.sub("", raw)
    pieces, spans, cursor, length = [], [], 0, 0
    for m in WORD.finditer(raw):
        prefix = raw[cursor:m.start()]
        phrase = m[2]
        pieces.extend((prefix, phrase))
        start = length + len(prefix)
        codes = [int(x) for x in re.findall(r"\bH(\d{4,5})\b", m[3] or "")]
        if codes:
            spans.append((start,start+len(phrase),codes))
        length = start + len(phrase)
        cursor = m.end()
    pieces.append(raw[cursor:])
    expanded = "".join(pieces)
    if "\\" in expanded:
        raise ValueError("Unsupported inline marker: "+expanded[:200])
    # Normalize whitespace while preserving word adjacency, punctuation, and
    # exact text spans; source annotation may tag several words with one lemma.
    clean = " ".join(expanded.split())
    result = []
    for start,end,codes in spans:
        prefix = expanded[:start]
        a = len(" ".join(prefix.split())) + int(bool(prefix and prefix[-1].isspace() and prefix.strip()))
        b = a + len(" ".join(expanded[start:end].split()))
        if clean[a:b] != " ".join(expanded[start:end].split()):
            raise ValueError("Invalid word span")
        result.append({"start":a,"end":b,"ids":codes})
    return clean,result

def read_lsg(path):
    if digest(path.read_bytes()) != SOURCE_SHA:
        raise ValueError("LSG source hash changed; new review required")
    rows, books, chapters = [], set(), set()
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not name.endswith(".usfm"):
                continue
            content = z.read(name).decode("utf-8-sig")
            book = re.match(r"\\id\s+(\S+)",content)[1]
            if book not in USFM:
                continue
            if book in books: raise ValueError("Duplicate book")
            books.add(book)
            chapter = None
            current = None
            chunks = []
            def flush():
                if current is None: return
                text,spans = verse_text(" ".join(chunks))
                rows.append({"sourceRef":current,"target":current,"mappingMethod":"identity","text":text,"strongSpans":spans})
            for line in content.splitlines():
                line=line.strip()
                if not line: continue
                if m:=re.fullmatch(r"\\c\s+(\d+)",line):
                    flush(); current=None; chunks=[]
                    chapter=int(m[1]); chapters.add((book,chapter))
                elif m:=re.fullmatch(r"\\v\s+(\d+)(?:\s+(.*))?",line):
                    flush(); current=ref(book,chapter,int(m[1])); chunks=[m[2] or ""]
                elif m:=PAR.match(line):
                    if line[m.end():]:
                        if current is None:raise ValueError(f"Text outside verse {book}.{chapter}: {line[:250]}")
                        chunks.append(line[m.end():])
                elif HEAD.match(line):
                    # Introductions and section titles are editorial, not scripture.
                    continue
                else:raise ValueError("Unsupported source line: "+line[:100])
            flush()
    ids=[r["sourceRef"] for r in rows]
    if books!=set(USFM) or len(chapters)!=929 or len(ids)!=len(set(ids)) or len(ids)!=23211:
        raise ValueError("Unexpected LSG book/chapter/verse inventory")
    return sorted(rows,key=lambda x:sort_ref(x["sourceRef"])),{}
