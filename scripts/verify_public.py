"""Verify deployed HTTPS catalog, immutable byte sizes/digests and all target IDs."""
import argparse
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
def matches_existing_descriptor(live, expected):
    # Allow only the exact historical BSB name before deployment.
    # Post-deploy verification still requires complete manifest equality.
    if (live is not None and expected.get("id") == "bsb"
            and expected.get("name") == "Berean Standard Bible"
            and live.get("name") == "Berean Standard Bible (Old Testament)"):
        live = dict(live, name=expected["name"])
    return live == expected

def verify(existing_only=False):
    expected=json.loads((ROOT/"build/manifest.json").read_bytes())
    live=json.loads(fetch("manifest.json"))
    if existing_only:
        if live.get("schemaVersion")!=expected["schemaVersion"]:
            raise ValueError("Live manifest schema mismatch")
        entries={e["id"]:e for e in live["editions"]}
        if len(entries)!=len(live["editions"]) or any(not matches_existing_descriptor(entries.get(e["id"]), e) for e in expected["editions"]):
            raise ValueError("Existing immutable public descriptors changed")
        extra=set(entries)-{e["id"] for e in expected["editions"]}
        if extra:
            release=json.loads((ROOT/"config/rv1909-release.json").read_bytes())
            if extra!={"rv1909"} or not release["mappingReviewed"] or entries["rv1909"]["sha256"]!=release["approvedPackageSha256"]:
                raise ValueError("Unexpected extra public edition")
    elif live!=expected:
        raise ValueError("Live manifest differs from reviewed build")
    reference=json.loads(gzip.decompress((ROOT/"build/jps1917/v1/tanakh.json.gz").read_bytes()))
    expected_ids={(v["book"],v["chapter"],v["verse"]) for v in reference["verses"]}
    if len(expected_ids)!=23202:
        raise ValueError("Invalid local Hebrew inventory")
    for edition in live["editions"]:
        data=fetch(edition["downloadPath"])
        if len(data)!=edition["sizeBytes"] or hashlib.sha256(data).hexdigest()!=edition["sha256"]:
            raise ValueError(f"Public package size/hash mismatch: {edition['id']}")
        raw=gzip.decompress(data)
        p=json.loads(raw)
        ids={(v["book"],v["chapter"],v["verse"]) for v in p["verses"]}
        if (len(raw)!=edition["uncompressedSizeBytes"] or p["editionId"]!=edition["id"]
            or p["version"]!=edition["version"] or len(ids)!=edition["verseCount"]
            or ids!=expected_ids or len(ids)!=len(p["verses"]) or any(not v["text"].strip() for v in p["verses"])):
            raise ValueError(f"Public package content mismatch: {edition['id']}")
        print("Verified live:",edition["id"],edition["version"],len(data),len(ids),edition["sha256"])
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--existing-only",action="store_true");args=parser.parse_args()
    for attempt in range(6):
        try:
            verify(args.existing_only)
            break
        except Exception as exc:
            if attempt==5:
                raise
            print("Waiting for CDN propagation:",type(exc).__name__,str(exc))
            time.sleep(10)
