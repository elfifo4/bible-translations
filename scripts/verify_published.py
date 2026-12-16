#!/usr/bin/env python3
"""Verify the public deployment against pinned release metadata."""
import gzip
import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://elfifo4.github.io/bible-translations/"
CONFIG = json.loads((ROOT / "config/release.json").read_text())

def get(path, limit):
    request = urllib.request.Request(BASE + path, headers={"Cache-Control": "no-cache", "User-Agent": "BibleTranslationsReleaseCheck/1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}: {path}")
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Response exceeds size limit")
        return raw

def verify():
    raw_manifest = get("manifest.json", 1024 * 1024)
    manifest = json.loads(raw_manifest)
    assert manifest["schemaVersion"] == 1
    local = json.loads((ROOT / "build/manifest.json").read_text())
    assert manifest == local, "Public manifest differs from verified local manifest"
    edition = next(e for e in manifest["editions"] if e["id"] == CONFIG["editionId"] and e["version"] == CONFIG["version"])
    path = f"{CONFIG['editionId']}/v{CONFIG['version']}/tanakh.json.gz"
    assert edition["downloadPath"] == path
    raw = get(path, 16 * 1024 * 1024)
    sha = hashlib.sha256(raw).hexdigest()
    assert sha == CONFIG["approvedPackageSha256"] == edition["sha256"]
    assert len(raw) == edition["sizeBytes"]
    uncompressed = gzip.decompress(raw)
    assert len(uncompressed) == edition["uncompressedSizeBytes"]
    payload = json.loads(uncompressed)
    assert payload["editionId"] == edition["id"] and payload["version"] == edition["version"]
    ids = {(v["book"], v["chapter"], v["verse"]) for v in payload["verses"]}
    assert len(ids) == len(payload["verses"]) == edition["verseCount"] == 23202
    print(f"HTTPS verified: {BASE}manifest.json; {len(raw)} bytes; SHA-256 {sha}; {len(ids)} unique verses.")

if __name__ == "__main__":
    for attempt in range(1, 13):
        try:
            verify()
            break
        except Exception as exc:
            print(f"Attempt {attempt}: {exc}", flush=True)
            if attempt == 12:
                raise
            time.sleep(5)
