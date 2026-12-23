#!/usr/bin/env python3
"""Rebuild, audit and stage only the specifically reviewed LSG v1 bytes."""
import argparse
import gzip
import json
from pathlib import Path
from build import ROOT, APP_REF_URL, REF_URL, digest, get_archive, json_bytes
from build_lsg1910 import key, SOURCE_ONLY
from lsg1910_source import ARCHIVE_URL, SOURCE_SHA, SOURCE_URL, read_lsg
from source_reconstruction import reconstruct
from partition_hebrew import reference_rows, licensed_rows, compare_sources
from rv1909_strong import read_lexemes
from audit_lsg1910 import audit, audit_hebrew
from release_bdl import read, run, flag_keys, depth, immutable_write
from validate_bdl import require, utf16


def strong_keys(result):
    keys = ["|".join((x["ref"], x["neighbor"], x["reason"], x.get("direction", ""))) for x in result["flags"]]
    require(len(keys) == len(set(keys)) == result["counts"]["flags"], "duplicate Strong flags")
    return set(keys)


def validate(payload, entry, data, raw, source, hebrew):
    require(payload["schemaVersion"] == payload["version"] == 1 and payload["editionId"] == "lsg1910" and
            payload["versification"] == "bible-rag-hebrew" and payload["sourceSha256"] == SOURCE_SHA and
            payload["source"] == SOURCE_URL, "payload identity")
    rows = payload["verses"]
    ids = {key(v) for v in rows}
    require(len(ids) == len(rows) == len(hebrew) == 23202 and ids == set(hebrew), "Hebrew inventory")
    require(len({(v["book"], v["chapter"]) for v in rows}) == 929 and len({v["book"] for v in rows}) == 39, "chapter inventory")
    sources = {r["sourceRef"]: r for r in source}
    require(len(sources) == len(source) == 23211, "source inventory")
    only = payload["sourceOnly"]
    require(len(only) == 3 and {r["sourceRef"] for r in only} == SOURCE_ONLY, "source-only inventory")
    for v in rows:
        sr = v["sourceRefs"]
        require(v["text"].strip() and utf16(v["text"]) <= 4000 and 0 < len(sr) <= 16 and
                sr[0] == v["sourceRef"] and len(set(sr)) == len(sr) and
                all(s in sources and utf16(s) <= 32 for s in sr) and utf16(v["mappingMethod"]) <= 64 and
                "splitOffsets" not in v, "verse contract " + key(v))
    for r in only:
        require(0 < utf16(r["text"]) <= 4000 and 0 < utf16(r["reason"]) <= 256, "source-only caps")
    reconstruct(rows, sources, only)
    require(depth(payload) <= 8 and 0 < len(data) <= 4*1024**2 and 0 < len(raw) <= 16*1024**2, "app package caps")
    require(entry["sha256"] == digest(data) and entry["sizeBytes"] == len(data) and entry["uncompressedSizeBytes"] == len(raw) and
            entry["id"] == "lsg1910" and entry["language"] == "fr" and entry["sourceSha256"] == SOURCE_SHA and
            entry["license"] == "Public Domain" and entry["downloadPath"] == "lsg1910/v1/tanakh.json.gz" and
            entry["schemaVersion"] == entry["version"] == 1 and entry["supportsPartitioning"] is False, "catalog contract")


def approved(release, checks, strong, hebrew):
    require(all(release.get(k) is True for k in ("mappingReviewed", "licenseReviewed", "appInventoryReviewed")), "release approval missing")
    for k, v in checks.items():
        require(release.get(k) == v, "approval digest mismatch " + k)
    for name, keys in (("reviewedStrongFlags", strong_keys(strong)), ("reviewedHebrewFlags", flag_keys(hebrew))):
        decisions = release.get(name, {})
        require(set(decisions) == keys and all(isinstance(v, str) and v.strip() for v in decisions.values()), "unreviewed flags " + name)
    require((ROOT / release["reviewDocument"]).is_file(), "missing review document")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT/"build")
    p.add_argument("--candidate", type=Path, default=ROOT/"lsg-candidate")
    p.add_argument("--source-zip", type=Path)
    p.add_argument("--hebrew-reference", type=Path)
    p.add_argument("--wlc-zip", type=Path)
    p.add_argument("--stage", action="store_true")
    a = p.parse_args()
    cfg = read(ROOT/"config/release.json")
    source_path = a.source_zip or get_archive(ARCHIVE_URL, ROOT/".cache/fraLSG_usfm.zip")
    he = a.hebrew_reference or get_archive(APP_REF_URL, ROOT/".cache/app-reference.jsonl")
    wlc = a.wlc_zip or get_archive(REF_URL, ROOT/".cache/oshb-v2.2.zip")
    require(digest(he.read_bytes()) == cfg["approvedAppReferenceSha256"] and digest(wlc.read_bytes()) == cfg["approvedReferenceSha256"], "reference pin mismatch")
    run("build_lsg1910.py", "--source-zip", source_path, "--v1-dir", a.out, "--out", a.candidate)
    entry = read(a.candidate/"candidate-manifest.json")["editions"][0]
    data = (a.candidate/entry["downloadPath"]).read_bytes()
    raw = gzip.decompress(data); payload = json.loads(raw)
    source, _ = read_lsg(source_path)
    hebrew = reference_rows(he)
    validate(payload, entry, data, raw, source, hebrew)
    matches = {k: v["wlcRef"] for k, v in compare_sources(hebrew, licensed_rows(wlc)).items()}
    strong = audit(payload["verses"], source, payload["sourceOnly"], read_lexemes(wlc), matches)
    hebrew_audit = audit_hebrew(payload, hebrew)
    strong_path = a.candidate/"strong-audit.json"; hebrew_path = a.candidate/"hebrew-audit-final.json"
    strong_path.write_bytes(json_bytes(strong)); hebrew_path.write_bytes(json_bytes(hebrew_audit))
    checks = {"approvedPackageSha256": digest(data), "approvedSourceSha256": digest(source_path.read_bytes()),
              "approvedReferenceSha256": digest(he.read_bytes()), "approvedWlcSha256": digest(wlc.read_bytes()),
              "approvedStrongAuditSha256": digest(strong_path.read_bytes()), "approvedHebrewAuditSha256": digest(hebrew_path.read_bytes())}
    (a.candidate/"checks.json").write_bytes(json_bytes(checks))
    print("LSG structural and reconstruction checks passed", checks, strong["counts"], "Hebrew flags", hebrew_audit["flagCount"])
    if not a.stage: return
    approved(read(ROOT/"config/lsg1910-release.json"), checks, strong, hebrew_audit)
    manifest = a.out/"manifest.json"; catalog = read(manifest)
    require(catalog["schemaVersion"] == 1 and [e["id"] for e in catalog["editions"]] == ["jps1917", "bsb", "rv1909", "bdl"], "unexpected existing manifest order")
    immutable_write(a.out/entry["downloadPath"], data)
    catalog["editions"].append(entry)
    manifest.write_bytes(json_bytes(catalog))
    print("LSG v1 staged", digest(data))

if __name__ == "__main__": main()
