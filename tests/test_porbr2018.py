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
