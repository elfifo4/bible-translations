import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from lsg1910_source import verse_text, read_lsg
from build_lsg1910 import map_rows
from release_lsg1910 import approved, strong_keys
from audit_lsg1910 import french_tokens
from source_reconstruction import reconstruct


class LsgTests(unittest.TestCase):
    def test_exact_text_and_markup(self):
        text, spans = verse_text(r"L’\w Éternel|strong=\"H3068\"\w* a dit: \w paix|strong=\"H7965\"\w*. \qs Pause\qs* \x + \xo 1:1 \xt Ex 3:2\x*".replace(r'\"','"'))
        self.assertEqual(text, 'L’Éternel a dit: paix. Pause')
        self.assertEqual([(text[x['start']:x['end']], x['ids']) for x in spans], [('Éternel',[3068]),('paix',[7965])])

    def test_unknown_markup_rejected(self):
        with self.assertRaises(ValueError): verse_text(r'Il dit \unknown texte')

    def test_source_hash_rejected(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'source.zip'; p.write_bytes(b'not the source')
            with self.assertRaisesRegex(ValueError, 'source hash changed'): read_lsg(p)

    def test_transfer_keeps_exact_source(self):
        source=[{'sourceRef':'GEN.1.1','text':'Première phrase. Début suivant.'},{'sourceRef':'GEN.1.2','text':'Suite.'}]
        refs=[{'book':'GEN','chapter':1,'verse':n} for n in (1,2)]
        override={'from':'GEN.1.1','to':'GEN.1.2','edge':'end','phrase':'Début suivant.','reason':'test', 'sourceText':source[0]['text'],'targetText':source[1]['text']}
        rows, only=map_rows(source,refs,[override])
        self.assertEqual([v['text'] for v in rows], ['Première phrase.','Début suivant. Suite.'])
        reconstruct(rows,{v['sourceRef']:v for v in source},only)
        with self.assertRaises(ValueError): map_rows(source,refs,[dict(override,sourceText='stale')])

    def test_french_diagnostic_tokens(self):
        self.assertEqual(french_tokens('L’Éternel et ses premiers-nés'), ['eternel','premiers','nes'])

    def test_release_approval_fail_closed(self):
        s={'flags':[], 'counts':{'flags':0}}; h={'flags':[], 'flagCount':0}
        with self.assertRaisesRegex(ValueError,'missing'): approved({}, {}, s,h)
        cfg={'mappingReviewed':True,'licenseReviewed':True,'appInventoryReviewed':True}
        with self.assertRaisesRegex(ValueError, 'digest'): approved(cfg, {'pin':'expected'},s,h)
        with self.assertRaisesRegex(ValueError, 'unreviewed'): approved(dict(cfg,reviewedStrongFlags={'bogus':'text'}),{},s,h)
        with self.assertRaises(ValueError): strong_keys({'flags':[], 'counts':{'flags':1}})
