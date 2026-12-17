"""Run reusable-skill dry-run checks for a second language, never publish."""
import json, re, zipfile, gzip
from build import ROOT,USFM,get_archive,digest,json_bytes
from build_bsb import read_bsb
from build_edition import map_edition

def main():
    canonical=ROOT/".agents/skills/add-bible-translation/SKILL.md"
    wrapper=ROOT/".claude/skills/add-bible-translation/SKILL.md"
    for path in (canonical,wrapper):
        s=path.read_text()
        assert s.startswith("---\nname: add-bible-translation\ndescription: ")
        assert "\n---\n" in s
    assert ".agents/skills/add-bible-translation/SKILL.md" in wrapper.read_text()
    # CC BY 3.0 BR: source credits must be retained if used commercially.
    # This is a dry run, not a new edition in the production catalog.
    url="https://ebible.org/Scriptures/porbr2018_usfm.zip"
    archive=get_archive(url,ROOT/".cache/porbr2018_usfm.zip")
    report={"edition":"Bíblia Livre","language":"pt-BR","source":url,
            "license":"CC BY 3.0 BR","credit":"Diego Santos, Mario Sérgio, Marco Teles",
            "copyrightPage":"https://ebible.org/porbr2018/copyright.htm","sourceSha256":digest(archive.read_bytes()),"published":False}
    with zipfile.ZipFile(archive) as z:
        books=set()
        for name in z.namelist():
            if name.lower().endswith((".usfm",".sfm")):
                m=re.search(r"(?m)^\\id\s+(\S+)",z.read(name).decode("utf-8-sig"))
                if m:books.add(m[1])
    report["tanakhBooks"]=len(books&set(USFM));report["excludedBookCount"]=len(books-set(USFM))
    assert report["tanakhBooks"]==39
    try:
        rows,titles=read_bsb(archive)
        jps=json.loads(gzip.decompress((ROOT/"build/jps1917/v1/tanakh.json.gz").read_bytes()))
        mapped,audit,only=map_edition(rows,titles,jps,{})
        report.update(parsedSourceRows=len(rows),provisionalMapped=len(mapped),missing=len(audit["missing"]),issues=len(audit["issues"]),unusedSuperscriptions=len(audit["unusedSuperscriptions"]))
    except ValueError as e:
        report["strictParserBlocker"]=str(e)
    report["releaseReady"]=False
    report["runtimeAgentInvocationTested"]=False
    dest=ROOT/"edition-candidate"/"skill-dry-run.json"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(json_bytes(report))
    print("Skill dry run:",json.dumps(report,ensure_ascii=False))
if __name__=="__main__":
    main()
    # Full candidate import is opt-in by edition config; production staging is never invoked.
    if (ROOT/"config/porbr2018.json").exists():
        from build_porbr2018 import main as build_portuguese
        build_portuguese()
