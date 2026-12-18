import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from bdl_attribution import DISPLAY_LICENSE,CREDITS_URL,notice
from release_bdl import approved,immutable_write,flag_keys
from validate_bdl import utf16
from verify_public import verify_existing
from build import ROOT,digest

class BDLReleaseTests(unittest.TestCase):
    def test_attribution_display_and_notice(self):
        self.assertLessEqual(utf16(DISPLAY_LICENSE),300)
        self.assertIn("Original work available at https://door43.org/.",DISPLAY_LICENSE)
        self.assertIn(CREDITS_URL,DISPLAY_LICENSE)
        a=json.loads((ROOT/"docs/BDL_OFFICIAL_SOURCE_AUDIT.json").read_bytes())
        for n in a["contributors"]+a["checkingEntity"]:
            self.assertIn(n,notice())
        self.assertIn("Psalm 49:1",notice())
        self.assertEqual(digest(notice().encode()),json.loads((ROOT/"config/bdl-release.json").read_bytes())["approvedCreditsSha256"])
    def test_gate_fails_on_changed_digest_or_missing_flag(self):
        f={"ref":"GEN.1.1","neighbor":"GEN.1.2","type":"verse","direction":"next"}
        r={"flags":[f],"flagCount":1}
        fake={"mappingReviewed":True,"licenseReviewed":True,"appInventoryReviewed":True,
              "approvedPackageSha256":"pin","reviewedSpanishFlags":{next(iter(flag_keys(r))):"reviewed"},
              "reviewedHebrewFlags":{next(iter(flag_keys(r))):"reviewed"},"reviewDocument":"docs/BDL_V1_REVIEW.md"}
        approved(fake,{"approvedPackageSha256":"pin"},r,r)
        with self.assertRaises(ValueError):approved(fake,{"approvedPackageSha256":"bad"},r,r)
        changed=copy.deepcopy(fake);changed["reviewedHebrewFlags"]={}
        with self.assertRaises(ValueError):approved(changed,{"approvedPackageSha256":"pin"},r,r)
    def test_existing_manifest_first_publication(self):
        release=json.loads((ROOT/"config/bdl-release.json").read_bytes())
        base={"id":"jps1917","sha256":"unchanged"}
        bdl={"id":"bdl","sha256":release["approvedPackageSha256"]}
        catalog=lambda *e:{"schemaVersion":1,"editions":list(e)}
        verify_existing(catalog(base,bdl),catalog(base))
        verify_existing(catalog(base,bdl),catalog(base,bdl))
        verify_existing(catalog(base),catalog(base,bdl))
        with self.assertRaises(ValueError):verify_existing(catalog(base,dict(bdl,sha256="bad")),catalog(base))
        with self.assertRaises(ValueError):verify_existing(catalog(base,bdl),catalog(dict(base,sha256="bad")))
        with self.assertRaises(ValueError):verify_existing(catalog(base),catalog(base,dict(bdl,sha256="bad")))
    def test_immutable_write(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"v1/file"
            immutable_write(path,b"approved");immutable_write(path,b"approved")
            with self.assertRaises(ValueError):immutable_write(path,b"other")
            self.assertEqual(path.read_bytes(),b"approved")

if __name__=="__main__":unittest.main()
