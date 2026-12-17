import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from partition_alignment import LexicalModel, propose, parts_for
class PortugueseTests(unittest.TestCase):
    def test_two_parts(self):
        p=propose("Deus criou; luz.",["אלהים ברא","אור"],LexicalModel([],language="pt-BR"))
        self.assertEqual(parts_for("Deus criou; luz.",p["offsets"]),["Deus criou;"," luz."])
    def test_three_parts(self):
        t="Deus criou; luz; águas."
        p=propose(t,["אלהים ברא","אור","מים"],LexicalModel([],language="pt-BR"))
        self.assertEqual(parts_for(t,p["offsets"]),["Deus criou;"," luz;"," águas."])
    def test_contraction_not_stranded(self):
        t="Deus criou; da terra"
        p=propose(t,["אלהים ברא","ארץ"],LexicalModel([],language="pt-BR"))
        self.assertEqual(parts_for(t,p["offsets"]),["Deus criou;"," da terra"])
    def test_hash_bound_rule(self):
        from porbr2018_mapping import expand_rules
        from build import digest
        text="um dois"; review={"sourceSha256":"abc","rules":{"GEN.1.1":{"sha256":digest(text.encode()),"targets":["GEN.1.1","GEN.1.2"],"splitAt":[2],"reason":"fixture"}}}
        rows=[{"sourceRef":"GEN.1.1","text":text}]
        self.assertEqual([s["text"] for s in expand_rules(rows,{},review,"abc")["GEN.1.1"]["segments"]],["um","dois"])
        with self.assertRaises(ValueError): expand_rules(rows,{},review,"bad")
        with self.assertRaises(ValueError): expand_rules([{"sourceRef":"GEN.1.1","text":"um tres"}],{},review,"abc")
