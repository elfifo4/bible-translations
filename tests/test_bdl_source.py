import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from bdl_source import read_bdl

class BDLSourceTest(unittest.TestCase):
    def parse(self,body):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"fixture.xml"
            f.write_text('<usfx><book id="PSA"><id id="PSA">PSA</id><c id="1"/>'+body+'</book></usfx>',encoding="utf-8")
            return read_bdl(f,{"PSA"})
    def test_verse_metadata_and_reconstruction(self):
        rows,titles,meta=self.parse('<p sfm="ms">Livro 2</p><d>Salmo de Davi.</d><p><v id="1" bcv="PSA.1.1"/>Uma palavra <f caller="+"><ft>Nota </ft><fqa>original</fqa></f> e outra. <qs>Interlúdio</qs><ve/><v id="2" bcv="PSA.1.2"/>Texto\u200b intacto.<ve/></p>')
        self.assertEqual([x["text"] for x in rows],["Uma palavra e outra. Interlúdio","Texto\u200b intacto."])
        self.assertEqual(titles,{"PSA.1.1":"Salmo de Davi."})
        self.assertEqual(meta["headings"],[{"sourceRef":"PSA.1.1","marker":"ms","text":"Livro 2"}])
        self.assertEqual(meta["footnotes"][0]["fields"][1],{"marker":"fqa","text":"original"})
        self.assertEqual(meta["interludes"],[{"sourceRef":"PSA.1.1","text":"Interlúdio"}])
    def test_reject_invalid_markers(self):
        for bad in ['<p><v id="1" bcv="PSA.1.1"/>x</p>','<p><ve/></p>',
                    '<p><v id="1" bcv="PSA.1.2"/>x<ve/></p>',
                    '<p><v id="1" bcv="PSA.1.1"/>x<ve/><v id="1" bcv="PSA.1.1"/>y<ve/></p>',
                    '<p><v id="1" bcv="PSA.1.1"/><ve/></p>',
                    '<d>orphan</d>','<p>orphan text</p>','<p><f caller="+"><ft>note</ft></f></p>',
                    '<p><v id="1" bcv="PSA.1.1"/><x>unsupported</x><ve/></p>']:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.parse(bad)
if __name__=="__main__":
    unittest.main()
