"""Strict candidate-only parser for the pinned, repaired BDL USFX mirror."""
import xml.etree.ElementTree as ET

SOURCE_URL = "https://raw.githubusercontent.com/seven1m/open-bibles/3c3298f0e12b14f279c3080851e07745d8403d0a/por-bdl.usfx.xml"
SOURCE_SHA = "edf86d305e0ff637c142cad9bc26cf9259bea849b375213b1ba59f78bb464310"

def normalize(text):
    return " ".join(text.split())

def read_bdl(path, canon):
    root = ET.parse(path).getroot()
    if root.tag != "usfx":
        raise ValueError("not USFX")
    rows, titles, notes, interludes, headings, book_meta = [], {}, [], [], [], []
    seen, books, chapters = set(), set(), set()
    for book in root.findall("book"):
        bid = book.get("id")
        if bid not in canon:
            continue
        if bid in books or set(book.attrib) != {"id"}:
            raise ValueError("duplicate or invalid book " + bid)
        books.add(bid)
        chapter = 0
        verse = None
        pieces = []
        pending = []
        last = 0
        def require(ok, why):
            if not ok:
                raise ValueError(f"{bid}.{chapter}.{last}: {why}")
        def consume(text):
            if not text:
                return
            if verse is not None:
                pieces.append(text)
            else:
                require(not text.strip(), "orphan text")
        def leaf(node):
            require(not len(node), "unexpected nested " + node.tag)
            return normalize(node.text or "")
        def walk(node):
            nonlocal chapter, verse, last, pieces
            tag = node.tag
            attrs = set(node.attrib)
            if tag == "c":
                require(verse is None and not pending and attrs == {"id"} and not leaf(node), "invalid chapter")
                number = int(node.get("id"))
                require(number == chapter + 1, "nonconsecutive chapter")
                chapter, last = number, 0
                chapters.add((bid, chapter))
            elif tag == "v":
                require(verse is None and chapter > 0 and attrs == {"id", "bcv"} and not leaf(node), "invalid verse start")
                n = int(node.get("id"))
                s = f"{bid}.{chapter}.{n}"
                require(n == last+1 and s == node.get("bcv") and s not in seen, "nonconsecutive or duplicate verse")
                seen.add(s)
                verse, last, pieces = s, n, []
                for kind, text in pending:
                    if kind == "d":
                        require(s not in titles and n == 1, "invalid title anchor")
                        titles[s] = text
                    else:
                        headings.append({"sourceRef":s,"marker":kind,"text":text})
                pending.clear()
            elif tag == "ve":
                require(verse is not None and not attrs and not leaf(node), "orphan verse end")
                text = normalize("".join(pieces))
                require(bool(text), "empty verse")
                rows.append({"sourceRef":verse,"target":verse,"text":text,"mappingMethod":"identity"})
                verse, pieces = None, []
            elif tag == "f":
                require(verse is not None and attrs == {"caller"} and not (node.text or "").strip(), "invalid footnote")
                fields = []
                for child in node:
                    require(child.tag in {"ft","fqa"} and not child.attrib and not (child.tail or "").strip(), "unsupported footnote field")
                    fields.append({"marker":child.tag,"text":leaf(child)})
                require(bool(fields), "empty footnote")
                notes.append({"sourceRef":verse,"caller":node.get("caller"),"fields":fields})
            elif tag == "qs":
                require(verse is not None and not attrs, "orphan interlude")
                t = leaf(node)
                require(bool(t), "blank interlude")
                interludes.append({"sourceRef":verse,"text":t})
                pieces.append(node.text or "")
            elif tag == "d" or (tag == "p" and node.get("sfm") in {"ms","qa"}):
                require(verse is None and chapter > 0 and attrs == (set() if tag == "d" else {"sfm"}), "invalid heading")
                t = leaf(node)
                require(bool(t),"blank heading")
                pending.append((tag if tag == "d" else node.get("sfm"),t))
            elif tag in {"id","h","toc","mt","cl"}:
                require(verse is None and attrs == ({"id"} if tag=="id" else {"level"} if tag=="toc" else set()),"invalid metadata")
                book_meta.append({"book":bid,"chapter":chapter,"marker":tag,"attributes":dict(node.attrib),"text":leaf(node)})
            elif tag in {"p","q"}:
                require(not attrs or (tag=="p" and dict(node.attrib)=={"sfm":"m"}),"unsupported paragraph attributes")
                consume(node.text)
                for child in node:
                    walk(child)
                    consume(child.tail)
            else:
                raise ValueError("unsupported USFX marker "+tag)
        consume(book.text)
        for node in book:
            walk(node)
            consume(node.tail)
        require(verse is None and not pending, "unclosed verse or heading")
    if books != canon:
        raise ValueError("missing canon books")
    return rows,titles,{"footnotes":notes,"interludes":interludes,"headings":headings,"bookMetadata":book_meta,
                        "chapterCount":len(chapters),"bookCount":len(books)}
