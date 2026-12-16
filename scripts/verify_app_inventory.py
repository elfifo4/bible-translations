#!/usr/bin/env python3
"""Read-only full chapter/verse inventory check against local app chapter assets."""
import argparse
import gzip
import json
import re
from pathlib import Path
from build import APP_BOOKS, ref

def collect_assets(assets):
    expected = set()
    chapters = set()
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
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        count = raw.decode(encoding).count("׃")
        if not count:
            raise ValueError(f"No verse endings: {path.name}")
        expected.update(ref(book,c,v) for v in range(1,count+1))
    if len(chapters) != 929:
        raise ValueError(f"Expected 929 app chapter files; found {len(chapters)}")
    return expected

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--assets", type=Path, required=True)
    p.add_argument("--package", type=Path, required=True)
    args = p.parse_args()
    expected = collect_assets(args.assets)
    payload = json.loads(gzip.decompress(args.package.read_bytes()))
    ids = [ref(v["book"],v["chapter"],v["verse"]) for v in payload["verses"]]
    actual = set(ids)
    report = {"appVerseCount":len(expected),"packageVerseCount":len(ids),
              "missing":sorted(expected-actual),"extra":sorted(actual-expected),
              "duplicates":len(ids)-len(actual)}
    print(json.dumps(report,indent=2))
    if report["missing"] or report["extra"] or report["duplicates"]:
        raise SystemExit("APP INVENTORY MISMATCH")
    print("APP INVENTORY MATCH (verse-ending counts; not a semantic translation review).")

if __name__ == "__main__":
    main()
