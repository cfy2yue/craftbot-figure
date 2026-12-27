"""Offline citation checks. Every test record here is fictional."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "skills/craftbot-figure/scripts/check_sources.py"


class SourceCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.record = {
            "pmid": "00000000", "doi": "10.0000/FICTION", "pubYear": "2099",
            "title": "Imaginary panel β.",
            "authorList": {"author": [{"lastName": "Fictional"}]},
            "journalInfo": {"volume": "7", "journal": {"title": "Mock journal"}},
            "abstractText": "<b>Mock result</b> α &gt; β.\nA second sentence.",
        }
        self.entry = {
            "label": "demo", "record": "article.json", "pmid": "00000000",
            "doi": "10.0000/fiction", "journal": "Mock Journal", "year": 2099, "volume": 7,
            "first_author": "Fictional", "title": "Imaginary panel β",
            "quotes": ["α > β.", "A  second sentence."],
        }
        self.save_record(self.record)

    def save_record(self, record):
        (self.folder / "article.json").write_text(json.dumps(record), encoding="utf-8")

    def check(self, code, **changes):
        file = self.folder / "sources.json"
        file.write_text(json.dumps({"sources": [dict(self.entry, **changes)]}), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(CHECKER), str(file)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_adjacent_spans_and_single_record_search_result(self):
        self.assertIn("abstract 13-18, abstract 20-37", self.check(0))
        self.save_record({"hitCount": 1, "resultList": {"result": [self.record]}})
        del self.entry["pmid"]
        self.assertIn("metadata only", self.check(0, quotes=[]))

    def test_all_mismatches_are_reported_without_echoing_the_excerpt(self):
        fields = ("pmid", "doi", "journal", "year", "volume", "title", "first_author")
        result = self.check(1, **{k: "wrong" for k in fields}, quotes=["α < β.", "a fake phrase"])
        for field in fields:
            self.assertIn(field + " mismatch", result)
        self.assertIn("quote 1 absent", result)
        self.assertIn("quote 2 absent", result)
        self.assertNotIn("a fake phrase", result)

    def test_article_bound_full_text_is_separate_from_abstract(self):
        excerpt = self.folder / "proof.txt"
        excerpt.write_text("PMID 00000000\nMock text on page 5.", encoding="utf-8")
        options = {"text": "proof.txt", "locator": "p. 5", "quotes": ["Mock text"]}
        self.assertIn("p. 5 1-9", self.check(0, **options))
        self.assertIn("absent from abstract", self.check(1, quotes=options["quotes"]))
        self.assertIn("absent from p. 5", self.check(1, text="proof.txt", locator="p. 5"))
        excerpt.write_text("PMID 11111111\nMock text on page 5.", encoding="utf-8")
        self.assertIn("excerpt article ID mismatch", self.check(1, **options))
        self.assertIn("missing or empty locator", self.check(2, text="proof.txt"))

    def test_missing_ambiguous_or_unbound_source(self):
        self.assertIn("missing record", self.check(1, record="missing.json"))
        self.assertIn("outside manifest", self.check(2, record="../unexpected.json"))
        self.save_record({"hitCount": 2, "resultList": {"result": [self.record]}})
        self.assertIn("save one", self.check(2))
        del self.entry["pmid"], self.entry["doi"]
        self.assertIn("pmid or doi", self.check(2))

    def test_empty_or_mistyped_quotes_do_not_silently_pass(self):
        self.assertIn("unknown field", self.check(2, quote="mock text"))
        self.assertIn("non-empty", self.check(2, quotes=[" "]))
        self.assertIn("non-empty", self.check(2, quotes="mock text"))
        self.save_record(dict(self.record, abstractText=""))
        self.assertIn("obtain PDF", self.check(1))


if __name__ == "__main__":
    unittest.main()
