import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_edition import map_edition
from partition_alignment import LexicalModel, propose, parts_for

def row(s,t):
    return {"sourceRef":s,"target":s,"mappingMethod":"identity","text":t}
def target(n,s):
    return {"book":"GEN","chapter":1,"verse":n,"sourceRefs":[s]}

class EditionTests(unittest.TestCase):
    def test_unresolved_split_never_duplicates(self):
        m,a,o=map_edition([row("GEN.1.1","uno dos")],{},{"verses":[target(1,"GEN.1.1"),target(2,"GEN.1.1")]},{})
        self.assertEqual(m,{})
        self.assertEqual(len(a["missing"]),2)
    def test_reviewed_split_reconstructs(self):
        r={"overrides":{"GEN.1.1":{"sourceText":"uno dos","reason":"test","segments":[{"target":"GEN.1.1","text":"uno"},{"target":"GEN.1.2","text":"dos"}]}}}
        m,a,o=map_edition([row("GEN.1.1","uno dos")],{},{"verses":[target(1,"GEN.1.1"),target(2,"GEN.1.1")]},r)
        self.assertEqual([v["text"] for v in m.values()],["uno","dos"])
        self.assertFalse(a["missing"])
    def test_stale_override_rejected(self):
        with self.assertRaises(ValueError):
            map_edition([row("GEN.1.1","uno")],{},{"verses":[target(1,"GEN.1.1")]},{"overrides":{"GEN.1.1":{"sourceText":"dos","reason":"test","segments":[]}}})
    def test_spanish_lexical_proposal(self):
        model=LexicalModel([],language="es")
        text="Dios crió; ¿luz?"
        p=propose(text,["אלהים ברא","אור"],model)
        self.assertIsNotNone(p)
        self.assertEqual(parts_for(text,p["offsets"]),["Dios crió;"," ¿luz?"])

