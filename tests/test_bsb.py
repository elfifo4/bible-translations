import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_bsb import candidate

def row(source,text,target=None):
    return {"sourceRef":source,"target":target or source,"text":text,"mappingMethod":"alternate" if target else "identity"}

def jps(*pairs):
    return {"verses":[{"book":t.split(".")[0],"chapter":int(t.split(".")[1]),"verse":int(t.split(".")[2]),"sourceRefs":s} for t,s in pairs],"sourceOnly":[]}

class BsbTests(unittest.TestCase):
    def test_identity_and_shift(self):
        data=jps(("GEN.1.1",["GEN.1.1"]),("JOL.4.1",["JOL.3.1"]))
        m,a,_=candidate([row("GEN.1.1","First"),row("JOL.3.1","Second")],{},data,{})
        self.assertEqual(m["JOL.4.1"]["text"],"Second")
        self.assertFalse(a["missing"])
        self.assertFalse(a["issues"])

    def test_psalm_title_from_bsb_only(self):
        data=jps(("PSA.3.1",["PSA.3.1"]),("PSA.3.2",["PSA.3.1"]))
        m,a,_=candidate([row("PSA.3.1","Body")],{"PSA.3.1":"Title"},data,{})
        self.assertEqual(m["PSA.3.1"]["text"],"Title")
        self.assertEqual(m["PSA.3.2"]["text"],"Body")
        self.assertFalse(a["missing"])

    def test_unresolved_split_not_invented(self):
        data=jps(("GEN.1.1",["GEN.1.1"]),("GEN.1.2",["GEN.1.1"]))
        m,a,_=candidate([row("GEN.1.1","First Second")],{},data,{})
        self.assertEqual(m,{})
        self.assertEqual(len(a["missing"]),2)
        self.assertEqual(len(a["issues"]),1)

    def test_reviewed_split_preserves_text(self):
        data=jps(("GEN.1.1",["GEN.1.1"]),("GEN.1.2",["GEN.1.1"]))
        override={"GEN.1.1":{"reason":"reviewed","sourceText":"First Second","segments":[{"target":"GEN.1.1","text":"First"},{"target":"GEN.1.2","text":"Second"}]}}
        m,a,_=candidate([row("GEN.1.1","First Second")],{},data,override)
        self.assertFalse(a["issues"])
        self.assertFalse(a["missing"])
        self.assertEqual(m["GEN.1.2"]["text"],"Second")
        with self.assertRaises(ValueError):
            candidate([row("GEN.1.1","Changed text")],{},data,override)

    def test_conflicting_alternate_blocks(self):
        data=jps(("JOL.4.1",["JOL.3.1"]))
        _,a,_=candidate([row("JOL.3.1","Verse","JOL.4.2")],{},data,{})
        self.assertTrue(a["issues"])

    def test_unreviewed_join_blocks(self):
        data=jps(("GEN.1.1",["GEN.1.1","GEN.1.2"]))
        _,a,_=candidate([row("GEN.1.1","First"),row("GEN.1.2","Second")],{},data,{})
        self.assertTrue(a["issues"])

if __name__=="__main__":
    unittest.main()
