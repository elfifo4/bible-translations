import unittest
from scripts.build import parse_usfm, map_rows, map_app_rows, digest, json_bytes

class ImportTests(unittest.TestCase):
    def test_identity(self):
        rows = parse_usfm("\\id GEN\n\\c 1\n\\p\n\\v 1 In the beginning.\n\\v 2 Second verse.")
        self.assertEqual(rows[0]["target"], "GEN.1.1")
        self.assertEqual(rows[1]["text"], "Second verse.")
    def test_alternate_prefix(self):
        rows = parse_usfm("\\id JOL\n\\c 3\n\\v 1 (4-1) For behold.")
        self.assertEqual(rows[0]["target"], "JOL.4.1")
        self.assertEqual(rows[0]["sourceRef"], "JOL.3.1")
    def test_explicit_alternate(self):
        rows = parse_usfm("\\id MAL\n\\c 4\n\\v 1 \\va 3-19\\va* Text")
        self.assertEqual(rows[0]["target"], "MAL.3.19")
    def test_notes_and_continuation(self):
        rows = parse_usfm("\\id GEN\n\\c 1\n\\v 1 In the \\nd LORD\\nd* \\f + \\ft note\\f* \n\\q1 beginning.\n\\s1 Heading\n\\v 2 Text")
        self.assertEqual(rows[0]["text"], "In the LORD beginning.")
    def test_unknown_marker_rejected(self):
        with self.assertRaises(ValueError):
            parse_usfm("\\id GEN\n\\c 1\n\\v 1 Text \\unknown content")
    def test_unsupported_bridge_rejected(self):
        with self.assertRaises(ValueError):
            parse_usfm("\\id GEN\n\\c 1\n\\v 1-2 Combined")
    def test_conflicting_alternate_rejected(self):
        with self.assertRaises(ValueError):
            parse_usfm("\\id JOL\n\\c 3\n\\v 1 \\va 4-1\\va* (4-2) Text")
    def test_collision_and_missing(self):
        rows = parse_usfm("\\id GEN\n\\c 1\n\\v 1 First\n\\v 2 (1-1) Second")
        mapped, audit = map_rows(rows, {"GEN.1.1", "GEN.1.2"}, {})
        self.assertEqual(audit["missing"], ["GEN.1.2"])
        self.assertEqual(len(audit["collisions"]), 1)
        self.assertEqual(mapped["GEN.1.1"]["text"], "First")
    def test_reviewed_override(self):
        rows = parse_usfm("\\id GEN\n\\c 1\n\\v 1 Combined")
        mapped, audit = map_rows(rows, {"GEN.1.1", "GEN.1.2"},
                                 {"GEN.1.1": {"targets": ["GEN.1.1", "GEN.1.2"], "reason": "Reviewed fixture"}})
        self.assertEqual(audit["missing"], [])
        self.assertEqual(mapped["GEN.1.2"]["sourceRef"], "GEN.1.1")
    def test_deterministic_json(self):
        self.assertEqual(digest(json_bytes({"b": 2, "a": 1})), digest(json_bytes({"a": 1, "b": 2})))

    def test_split_inline_psalm(self):
        rows = parse_usfm("\\id PSA\n\\c 3\n\\v 1 (3-1) A Psalm. (3-2) LORD, help.")
        mapped, audit, only = map_app_rows(rows, {"PSA.3.1","PSA.3.2"}, {})
        self.assertEqual(mapped["PSA.3.1"]["text"],"A Psalm.")
        self.assertEqual(mapped["PSA.3.2"]["text"],"LORD, help.")
        self.assertEqual(audit["missing"],[])
    def test_join_app_commandments(self):
        rows = parse_usfm("\\id EXO\n\\c 20\n\\v 2 First.\n\\v 3 Second.")
        mapped, audit, _ = map_app_rows(rows,{"EXO.20.2"},{})
        self.assertEqual(mapped["EXO.20.2"]["text"],"First. Second.")
        self.assertEqual(mapped["EXO.20.2"]["sourceRefs"],["EXO.20.2","EXO.20.3"])
        self.assertEqual(audit["collisions"],[])
    def test_textual_variant_kept(self):
        rows = parse_usfm("\\id NEH\n\\c 7\n\\v 68 Horses.\n\\v 69 Camels.")
        mapped, audit, only = map_app_rows(rows,{"NEH.7.68"},{})
        self.assertEqual(mapped["NEH.7.68"]["text"],"Camels.")
        self.assertEqual(only[0]["text"],"Horses.")
        self.assertEqual(audit["missing"],[])

    def test_psalm_book_heading_not_verse(self):
        rows = parse_usfm("\\id PSA\n\\c 42\n\\v 1 BOOK II (42-1) Heading. (42-2) Verse.")
        mapped, audit, _ = map_app_rows(rows, {"PSA.42.1","PSA.42.2"}, {})
        self.assertEqual(mapped["PSA.42.1"]["text"],"Heading.")
        self.assertEqual(mapped["PSA.42.2"]["text"],"Verse.")
        self.assertEqual(audit["collisions"],[])
    def test_psalm_70_reviewed_split(self):
        rows = parse_usfm("\\id PSA\n\\c 70\n\\v 1 For the Leader. A Psalm of David; to make memorial. O God, to deliver me, O LORD, to help me, make haste.\\n\\v 2 Second.")
        mapped, audit, _ = map_app_rows(rows, {"PSA.70.1","PSA.70.2","PSA.70.3"}, {})
        self.assertEqual(mapped["PSA.70.1"]["text"],"For the Leader. A Psalm of David; to make memorial.")
        self.assertTrue(mapped["PSA.70.2"]["text"].startswith("O God"))
        self.assertEqual(audit["missing"],[])
    def test_joshua_textual_variants(self):
        rows = parse_usfm("\\id JOS\n\\c 21\n\\v 36 Reuben.\\n\\v 37 Other cities.\\n\\v 38 Gad.")
        mapped, audit, only = map_app_rows(rows, {"JOS.21.36"}, {})
        self.assertEqual(len(only),2)
        self.assertEqual(mapped["JOS.21.36"]["text"],"Gad.")
        self.assertEqual(audit["missing"],[])
    def test_app_boundary_shifts(self):
        rows = parse_usfm("\\id JER\n\\c 31\n\\v 1 First.\\n\\v 2 Second.")
        mapped, audit, _ = map_app_rows(rows, {"JER.30.25","JER.31.1"}, {})
        self.assertEqual(mapped["JER.30.25"]["text"],"First.")
        self.assertEqual(audit["missing"],[])
