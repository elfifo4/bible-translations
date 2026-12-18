"""Edition display names must not contain Christian canon subset labels."""
import ast
import json
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TERMS = (
    "Old Testament", "OT", "Altes Testament", "Ancien Testament",
    "Antiguo Testamento", "Antigo Testamento", "Ветхий Завет",
    "Antico Testamento", "Oude Testament", "Stary Testament",
    "Gamla testamentet", "Det gamle testamente", "Vanha testamentti",
)
FORBIDDEN = re.compile(
    r"(?<!\w)(?:" + "|".join(
        r"[\s\-]+".join(re.escape(word) for word in term.split()) for term in TERMS
    ) + r")(?!\w)", re.IGNORECASE,
)


def named_values(node, location="$"):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "name":
                yield location + ".name", value
            yield from named_values(value, location + "." + key)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from named_values(value, f"{location}[{index}]")


class EditionNameTests(unittest.TestCase):
    def assert_name(self, name):
        self.assertIsInstance(name, str)
        self.assertIsNone(FORBIDDEN.search(name), f"Forbidden canon label in edition name: {name!r}")

    def test_forbidden_labels_and_case(self):
        for term in TERMS:
            for variant in (term, term.lower(), term.upper(), term.replace(" ", "-")):
                with self.subTest(variant=variant):
                    self.assertIsNotNone(FORBIDDEN.search(f"Edition ({variant})"))
        for allowed in ("Berean Standard Bible", "JPS Tanakh 1917", "Reina-Valera 1909", "Hot Edition"):
            with self.subTest(allowed=allowed):
                self.assert_name(allowed)

    def test_config_names(self):
        for path in sorted((ROOT / "config").glob("*.json")):
            for loc, name in named_values(json.loads(path.read_text(encoding="utf-8"))):
                with self.subTest(file=path.name, location=loc):
                    self.assert_name(name)

    def test_literal_builder_names(self):
        for path in sorted((ROOT / "scripts").glob("build*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    for key, value in zip(node.keys, node.values):
                        if (isinstance(key, ast.Constant) and key.value == "name"
                                and isinstance(value, ast.Constant) and isinstance(value.value, str)):
                            with self.subTest(file=path.name, line=node.lineno):
                                self.assert_name(value.value)

    def test_built_manifest_names(self):
        path = ROOT / "build" / "manifest.json"
        if not path.is_file():
            if os.getenv("REQUIRE_BUILT_MANIFEST") == "1":
                self.fail(f"Required built manifest missing: {path}")
            self.skipTest("Clean checkout; required post-build check runs after staging")
        editions = json.loads(path.read_text(encoding="utf-8"))["editions"]
        self.assertTrue(editions)
        for edition in editions:
            with self.subTest(edition=edition["id"]):
                self.assert_name(edition["name"])

    def test_existing_only_transition(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from verify_public import matches_existing_descriptor
        expected = {"id": "bsb", "name": "Berean Standard Bible", "sha256": "x", "version": 1}
        old = dict(expected, name="Berean Standard Bible (Old Testament)")
        self.assertTrue(matches_existing_descriptor(old, expected))
        self.assertTrue(matches_existing_descriptor(expected, expected))
        for changed in (dict(old, sha256="y"), dict(old, version=2), dict(old, name="Other"), None):
            self.assertFalse(matches_existing_descriptor(changed, expected))
        self.assertFalse(matches_existing_descriptor(dict(old, id="other"), dict(expected, id="other")))


if __name__ == "__main__":
    unittest.main()
