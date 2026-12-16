"""Independent behavioral reconstruction; no private application code or assets."""
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from build import BOOK_MAP, APP_BOOKS, ref

EMET = {"JOB", "PSA", "PRO"}
ALGORITHM = "accent-parity-2"
ASCII_WS = r"[ \t\n\r\f\v]"
MARKS = {"ole_yored": "֫.*?" + ASCII_WS + "?.*?֥", "atnachta": "֑",
         "zaqef_qaton": "֔", "tarcha": "֖", "ravia": "֗", "paseq": "׀"}

def normalized(text):
    return re.sub("[\u00a0\u202f\u2009]", " ", text).strip()

def prepare(text):
    return normalized(text).replace("־", "־ ").removesuffix("׃").strip()

def split_words(text):
    return re.split(ASCII_WS + "(?!׀)", text)

def partition(text, book):
    """Input: one verse without verse letter; offsets into prepared text, Python indices.
    The app's verse-letter prefix does not change accent matching within verse content.
    Preserve raw divider ordering and record anomalies instead of repairing them.
    """
    body = prepare(text)
    priorities = ["ole_yored", "atnachta", "zaqef_qaton"]
    priorities += ["ravia", "tarcha"] if book in EMET else ["tarcha", "ravia"]
    priorities += ["paseq"]
    matches = {name: re.search(pattern + ".*?" + ASCII_WS, body)
               for name, pattern in MARKS.items()}
    selected = next((x for x in priorities if matches[x]), None)
    accents = [selected] if selected else []
    if selected == "ole_yored" and matches["atnachta"]:
        accents.append("atnachta")
    offsets = [matches[a].end() - 1 for a in accents]
    result = {"isEmet": book in EMET, "accents": accents, "offsets": offsets,
              "partCount": len(offsets) + 1, "anomaly": None, "parts": []}
    if offsets != sorted(set(offsets)):
        result.update(partCount=None, anomaly="reversed_or_duplicate_dividers")
        return result
    ends = [0] + offsets + [len(body)]
    parts = [body[a:b].strip() for a,b in zip(ends,ends[1:])]
    if not all(re.search("[א-ת]", p) for p in parts):
        result.update(partCount=None, anomaly="empty_hebrew_part")
        return result
    result["parts"] = parts
    return result

def signature(text):
    # Canonical normalization permits combining-mark order differences, not changes
    # of letters, vowels, accents or boundaries. Collapse display whitespace only.
    return unicodedata.normalize("NFD", " ".join(prepare(text).split()))

def boundary_signature(text):
    # Consonants and separators retain word/maqaf/paseq identity; selected
    # accents are compared independently by running both partition algorithms.
    # Ignore vocalization and meteg only for the equivalence of word boundaries,
    # not when selecting the actual accents.
    return " ".join(re.sub(r"[^א-ת־׀\s]", "", prepare(text)).split())

def tag(node):
    return node.tag.rsplit("}", 1)[-1]

def wlc_text(v):
    words = []
    for child in v:
        if tag(child) == "w":
            words.append("".join(child.itertext()).replace("/", ""))
        elif tag(child) == "seg":
            kind = child.get("type")
            if kind == "x-maqqef" and words:
                words[-1] += "־"
            elif kind == "x-paseq":
                words.append("׀")
            elif kind == "x-sof-pasuq" and words:
                words[-1] += "׃"
        elif tag(child) == "note":
            # Qere/ketiv variants are intentionally not flattened into a guessed text.
            return None
        else:
            return None
    return " ".join(words).replace("־ ", "־") if words else None

def licensed_rows(path):
    rows = {}
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not re.search(r"(?:^|/)wlc/[^/]+\.xml$", name, re.I):
                continue
            root = ET.fromstring(archive.read(name))
            for node in root.iter():
                if tag(node) != "verse" or not node.get("osisID"):
                    continue
                ids = node.get("osisID").split()
                if len(ids) != 1:
                    continue
                b,c,n = ids[0].split(".")
                key = ref(BOOK_MAP[b], int(c), int(n))
                if key in rows:
                    raise ValueError("duplicate licensed verse")
                body = wlc_text(node)
                if body:
                    rows[key] = body
    return rows

def reference_rows(path):
    import json
    rows = {}
    with path.open(encoding="utf-8") as source:
        for line in source:
            if not line.strip():
                continue
            v = json.loads(line)
            b = APP_BOOKS[int(re.match(r"^_(\d{2})_", v["verse_id"])[1])-1]
            key = ref(b, v["chapter"], v["verse"])
            if key in rows:
                raise ValueError("duplicate target verse")
            rows[key] = v["text_original"]
    if len(rows) != 23202 or len({k.rsplit(".",1)[0] for k in rows}) != 929:
        raise ValueError("incorrect reference inventory")
    return rows

def compare_sources(target, licensed):
    by_signature = defaultdict(list)
    for key, body in licensed.items():
        by_signature[(key.split(".")[0], boundary_signature(body))].append(key)
    result = {}
    for key, body in target.items():
        book = key.split(".")[0]
        raw = partition(body, book)
        if key in licensed and boundary_signature(body) == boundary_signature(licensed[key]):
            match = key
        else:
            candidates = by_signature[(book, boundary_signature(body))]
            match = candidates[0] if len(candidates) == 1 else None
        # Only licensed Hebrew text is included in any review output.
        licensed_partition = partition(licensed[match], book) if match else None
        parity = bool(match and raw["partCount"] == licensed_partition["partCount"]
                      and raw["accents"] == licensed_partition["accents"]
                      and [boundary_signature(p) for p in raw["parts"]] ==
                          [boundary_signature(p) for p in licensed_partition["parts"]])
        result[key] = {"partCount": raw["partCount"], "accents": raw["accents"],
                       "isEmet": raw["isEmet"], "anomaly": raw["anomaly"],
                       "referenceParity": parity, "exactTextParity": bool(match and signature(body)==signature(licensed[match])),
                       "parityReason": "matched_boundary" if parity else ("different_boundary" if match else "no_unique_consonantal_match"),
                       "wlcRef": match,
                       "parts": licensed_partition["parts"] if parity else [],
                       "offsets": licensed_partition["offsets"] if parity else [],
                       "referenceOffsets": raw["offsets"]}
    return result
