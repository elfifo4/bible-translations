"""Verify deployed HTTPS catalog, immutable byte sizes/digests and all target IDs."""
import gzip
import hashlib
import json
import time
import urllib.request
from pathlib import Path
from urllib.parse import urljoin
from build import ROOT

BASE="https://elfifo4.github.io/bible-translations/"
def fetch(path):
    url=urljoin(BASE,path)
    if not url.startswith(BASE):
        raise ValueError("unexpected catalog URL")
    req=urllib.request.Request(url,headers={"User-Agent":"BibleTranslations/1.0","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=30) as response:
        return response.read(20_000_001)
def verify():
    expected=json.loads((ROOT/"build/manifest.json").read_bytes())
    live=json.loads(fetch("manifest.json"))
    if live!=expected:
        raise ValueError("Live manifest differs from reviewed build")
    for edition in live["editions"]:
        data=fetch(edition["downloadPath"])
        if len(data)!=edition["sizeBytes"] or hashlib.sha256(data).hexdigest()!=edition["sha256"]:
            raise ValueError(f"Public package size/hash mismatch: {edition['id']}")
        raw=gzip.decompress(data)
        p=json.loads(raw)
        ids={(v["book"],v["chapter"],v["verse"]) for v in p["verses"]}
        if (len(raw)!=edition["uncompressedSizeBytes"] or p["editionId"]!=edition["id"]
            or p["version"]!=edition["version"] or len(ids)!=edition["verseCount"]
            or len(ids)!=len(p["verses"]) or any(not v["text"].strip() for v in p["verses"])):
            raise ValueError(f"Public package content mismatch: {edition['id']}")
        print("Verified live:",edition["id"],edition["version"],len(data),len(ids),edition["sha256"])
if __name__=="__main__":
    for attempt in range(6):
        try:
            verify()
            break
        except Exception as exc:
            if attempt==5:
                raise
            print("Waiting for CDN propagation:",type(exc).__name__,str(exc))
            time.sleep(10)
