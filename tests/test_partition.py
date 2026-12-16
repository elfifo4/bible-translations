import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from partition_hebrew import partition, signature, compare_sources
from partition_alignment import parts_for, utf16, LexicalModel, propose

class HebrewTests(unittest.TestCase):
    def test_unsplit(self):
        self.assertEqual(partition("אָב׃","GEN")["partCount"],1)
    def test_first_accent(self):
        p=partition("א֑ ב֑ ג׃","GEN")
        self.assertEqual(p["parts"],["א֑","ב֑ ג"])
    def test_priority(self):
        t="א֖ ב֗ ג׃"
        self.assertEqual(partition(t,"GEN")["accents"],["tarcha"])
        self.assertEqual(partition(t,"PSA")["accents"],["ravia"])
    def test_compound_even_outside_emet(self):
        t="א֫ ב֥ ג֑ ד׃"
        self.assertEqual(partition(t,"GEN")["partCount"],3)
        self.assertEqual(partition(t,"PSA")["accents"],["ole_yored","atnachta"])
    def test_reverse_flag(self):
        self.assertIsNone(partition("א֑ ב֫ ג֥ ד׃","PSA")["partCount"])
    def test_maqaf_space_and_nbsp(self):
        self.assertEqual(partition("א֑־ב\u00a0ג׃","GEN")["parts"],["א֑־","ב ג"])
    def test_paseq(self):
        self.assertEqual(partition("א ׀ ב׃","GEN")["accents"],["paseq"])
    def test_parity_and_mismatch(self):
        result=compare_sources({"GEN.1.1":"א֑ ב׃","GEN.1.2":"ג֑ ד׃"},
                               {"GEN.1.1":"א֑ ב׃","GEN.1.2":"ג֔ ד׃"})
        self.assertTrue(result["GEN.1.1"]["referenceParity"])
        self.assertFalse(result["GEN.1.2"]["referenceParity"])
        self.assertEqual(result["GEN.1.2"]["parts"],[])

class OffsetTests(unittest.TestCase):
    def test_roundtrip_utf16(self):
        t="A 🌍 world"
        self.assertEqual(utf16(t[:3]),4)
        self.assertEqual(parts_for(t,[4]),["A 🌍"," world"])
        with self.assertRaises(ValueError): parts_for(t,[3])
    def test_three(self):
        self.assertEqual(parts_for("one two three",[3,7]),["one"," two"," three"])
    def test_bad_offsets(self):
        for o in ([0],[2],[3,3],[7,3],[13],[3,7,9]):
            with self.subTest(o=o), self.assertRaises(ValueError):
                parts_for("one two three",o)
    def test_grapheme(self):
        with self.assertRaises(ValueError): parts_for("a\u0301 b",[2])
    def test_semantic_proposal(self):
        model=LexicalModel([])
        t="God created the heaven and earth"
        p=propose(t,["אלהים ברא","שמים ארץ"],model)
        self.assertIsNotNone(p)
        self.assertEqual(p["offsets"],[11])
    def test_no_evidence_abstains(self):
        self.assertIsNone(propose("the quick brown fox",["אבג","דהו"],LexicalModel([])))

if __name__=="__main__":
    unittest.main()

class BoundaryParityTests(unittest.TestCase):
    def test_ignore_vocalization_only_for_boundary_parity(self):
        result=compare_sources({"GEN.1.1":"א֑ בָ׃"},{"GEN.1.1":"א֑ בַ׃"})["GEN.1.1"]
        self.assertTrue(result["referenceParity"])
        self.assertFalse(result["exactTextParity"])
    def test_reject_shifted_accent(self):
        result=compare_sources({"GEN.1.1":"א֑ ב ג׃"},{"GEN.1.1":"א ב֑ ג׃"})["GEN.1.1"]
        self.assertFalse(result["referenceParity"])
    def test_reject_changed_consonants(self):
        result=compare_sources({"GEN.1.1":"א֑ ב׃"},{"GEN.1.1":"א֑ ג׃"})["GEN.1.1"]
        self.assertFalse(result["referenceParity"])
