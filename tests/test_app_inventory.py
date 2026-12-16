import unittest
from scripts.verify_app_inventory import decode_asset

class EncodingTests(unittest.TestCase):
    def test_utf16_both_endians(self):
        text = "א פסוק׃"
        self.assertEqual(decode_asset(b"\xfe\xff" + text.encode("utf-16-be")), text)
        self.assertEqual(decode_asset(b"\xff\xfe" + text.encode("utf-16-le")), text)

    def test_utf8_with_and_without_bom(self):
        text = "א פסוק׃"
        self.assertEqual(decode_asset(text.encode("utf-8")), text)
        self.assertEqual(decode_asset(text.encode("utf-8-sig")), text)
