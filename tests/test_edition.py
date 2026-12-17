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


class StrongEvidenceTests(unittest.TestCase):
    def test_strong_part_proposal(self):
        from collections import Counter
        from rv1909_strong import strong_proposal
        p=strong_proposal("luz, tierra",[{"start":0,"end":3,"ids":[216]},{"start":5,"end":11,"ids":[776]}],[Counter({216:1}),Counter({776:1})])
        self.assertEqual(p["offsets"],[4])
    def test_no_cut_inside_annotated_phrase(self):
        from collections import Counter
        from rv1909_strong import strong_proposal
        self.assertIsNone(strong_proposal("la gran luz",[{"start":0,"end":11,"ids":[216,776]}],[Counter({216:1}),Counter({776:1})]))
    def test_strong_split_provenance(self):
        from rv1909_strong import source_spans
        s={"GEN.1.1":{"text":"luz tierra","strongSpans":[{"start":0,"end":3,"ids":[216]},{"start":4,"end":10,"ids":[776]}]}}
        self.assertEqual(source_spans({"text":"tierra","sourceRefs":["GEN.1.1"]},s),[{"start":0,"end":6,"ids":[776]}])

class ReleaseGateTests(unittest.TestCase):
    def test_no_partial_edition(self):
        from release_rv1909 import validate_candidate
        from rv1909_source import SOURCE_SHA
        with self.assertRaisesRegex(ValueError,"exact Hebrew ID set"):
            validate_candidate({"schemaVersion":1,"editionId":"rv1909","version":1,"versification":"bible-rag-hebrew","sourceSha256":SOURCE_SHA,"verses":[]},[],set())

class ReconstructionTests(unittest.TestCase):
    def test_split_then_join(self):
        from source_reconstruction import reconstruct
        sources={"GEN.1.1":{"text":"uno dos tres","strongSpans":[]},"GEN.1.2":{"text":"cuatro","strongSpans":[]}}
        rows=[{"book":"GEN","chapter":1,"verse":1,"text":"uno dos","sourceRefs":["GEN.1.1"]},{"book":"GEN","chapter":1,"verse":2,"text":"tres cuatro","sourceRefs":["GEN.1.1","GEN.1.2"]}]
        self.assertEqual(len(reconstruct(rows,sources)),2)
        rows[1]["text"]="dos tres cuatro"
        with self.assertRaises(ValueError):reconstruct(rows,sources)
