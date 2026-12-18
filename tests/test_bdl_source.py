import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from bdl_source import read_bdl
from build_bdl import restore_psalm49
from validate_bdl import hebrew_words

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
class BDLRestorationTest(unittest.TestCase):
    def test_heading_hebrew_comparison(self):
        expected="למנצח לבני קרח מזמור"
        self.assertEqual(hebrew_words("לַמְנַצֵּ֬חַ לִבְנֵי־קֹ֬רַח מִזְמֽוֹר׃"),expected)
        self.assertNotEqual(hebrew_words("למנצח לבני קרח שיר"),expected)

    def fixture(self):
        review=json.loads((Path(__file__).resolve().parents[1]/"config/bdl-overrides.json").read_text())
        text=review["editorialRestorations"][0]["expectedText"]
        donor={"book":"PSA","chapter":47,"verse":1,"text":text,
               "sourceRef":"PSA.47.1","sourceRefs":["PSA.47.1"],"mappingMethod":"provisionalSuperscription"}
        return {"PSA.47.1":donor},{"PSA.47.1":text},{"missing":["PSA.49.1"],"issues":[],
            "unusedSuperscriptions":[],"reconstructedSourceCount":23145},review
    def test_approved_parallel_heading(self):
        mapped,titles,audit,review=self.fixture()
        before=copy.deepcopy(mapped)
        provenance=restore_psalm49(mapped,titles,audit,review)
        self.assertEqual(mapped["PSA.47.1"],before["PSA.47.1"])
        self.assertEqual(mapped["PSA.49.1"]["text"],before["PSA.47.1"]["text"])
        self.assertEqual(mapped["PSA.49.1"]["sourceRefs"],["PSA.47.1"])
        self.assertEqual(mapped["PSA.49.1"]["editorialRestoration"],provenance)
        self.assertEqual(audit["upstreamMissing"],["PSA.49.1"])
        self.assertEqual(audit["missing"],[])
        self.assertNotIn("PSA.49.1",titles)
        with self.assertRaises(ValueError):
            restore_psalm49(mapped,titles,audit,review)
    def test_reject_unapproved_or_stale_restoration(self):
        for variant in ("donor_changed","target_present","additional_missing","incomplete_source","approval_missing","original_title_present","no_restoration"):
            with self.subTest(variant=variant):
                mapped,titles,audit,review=self.fixture()
                if variant=="donor_changed": titles["PSA.47.1"]="changed"
                if variant=="target_present": mapped["PSA.49.1"]=mapped["PSA.47.1"]
                if variant=="additional_missing": audit["missing"].append("PSA.50.1")
                if variant=="incomplete_source": audit["reconstructedSourceCount"]=0
                if variant=="approval_missing": review["editorialRestorations"][0]["approvedOn"]=""
                if variant=="original_title_present": titles["PSA.49.1"]="existing title"
                if variant=="no_restoration": review["editorialRestorations"]=[]
                with self.assertRaises(ValueError):
                    restore_psalm49(mapped,titles,audit,review)
if __name__=="__main__":
    unittest.main()
