#!/usr/bin/env python3
"""Read-only full chapter/verse inventory check against local app chapter assets."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path
if __package__:
    from .build import APP_BOOKS, ref
else:
    from build import APP_BOOKS, ref

def decode_asset(raw):
    return raw.decode("utf-16" if raw.startswith((b"\xfe\xff", b"\xff\xfe")) else "utf-8-sig")


def collect_assets(assets):
    expected = set()
    chapters = set()
    inventory = []
    total_bytes = 0
    for path in sorted(assets.glob("*.txt")):
        match = re.fullmatch(r"_(\d+)_.*-(\d+)\.txt", path.name)
        if not match:
            raise ValueError(f"Unexpected asset name: {path.name}")
        b, c = map(int, match.groups())
        if not 1 <= b <= len(APP_BOOKS) or c < 1:
            raise ValueError(f"Invalid book/chapter: {path.name}")
        book = APP_BOOKS[b-1]
        chapter_key = (book, c)
        if chapter_key in chapters:
            raise ValueError(f"Duplicate chapter: {path.name}")
        chapters.add(chapter_key)
        raw = path.read_bytes()
        total_bytes += len(raw)
        blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        inventory.append(f"{path.name}\t{blob}\n")
        count = decode_asset(raw).count("׃")
        if not count:
            raise ValueError(f"No verse endings: {path.name}")
        expected.update(ref(book,c,v) for v in range(1,count+1))
    if len(chapters) != 929:
        raise ValueError(f"Expected 929 app chapter files; found {len(chapters)}")
    fingerprint = hashlib.sha256("".join(inventory).encode()).hexdigest()
    return expected, fingerprint, total_bytes, len(chapters)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--expected-inventory-sha256", help="Fingerprint calculated from sorted Git tree filename/blob SHA pairs")
    args = p.parse_args()
    expected, fingerprint, size, chapters = collect_assets(args.assets)
    raw = args.package.read_bytes()
    payload = json.loads(gzip.decompress(raw))
    ids = [ref(v["book"],v["chapter"],v["verse"]) for v in payload["verses"]]
    actual = set(ids)
    report = {"appChapterCount": chapters, "appAssetBytes": size, "appInventorySha256": fingerprint,
              "packageSha256": hashlib.sha256(raw).hexdigest(), "appVerseCount":len(expected),"packageVerseCount":len(ids),
              "missing":sorted(expected-actual),"extra":sorted(actual-expected),
              "duplicates":len(ids)-len(actual)}
    print(json.dumps(report,indent=2))
    if args.expected_inventory_sha256 and fingerprint != args.expected_inventory_sha256:
        raise SystemExit("APP ASSET FINGERPRINT MISMATCH")
    if report["missing"] or report["extra"] or report["duplicates"]:
        raise SystemExit("APP INVENTORY MISMATCH")
    print("APP INVENTORY MATCH (verse-ending counts; not a semantic translation review).")

if __name__ == "__main__":
    main()
