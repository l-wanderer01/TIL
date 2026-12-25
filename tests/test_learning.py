import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from validate_learning import validate

BASE = {"schema_version": 1, "topics": {"retry-storm": {
    "next_review": "2026-12-26",
    "history": [{"id": "initial", "date": "2026-12-25", "score": 2,
                 "kind": "initial", "provisional": True, "note": "Initial."}]
}}}


class ValidateLearningTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "_data").mkdir()
        (self.root / "_backend").mkdir()
        (self.root / "_backend/test.md").write_text(
            "---\ntitle: Test\nlearning_id: retry-storm\n---\n", encoding="utf-8"
        )
        self.data = copy.deepcopy(BASE)

    def write(self):
        (self.root / "_data/learning.json").write_text(json.dumps(self.data), encoding="utf-8")

    def check_invalid(self):
        self.write()
        with self.assertRaises(ValueError):
            validate(self.root)

    def test_valid(self):
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_valid_unmeasured(self):
        self.data["topics"]["retry-storm"]["history"] = []
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_invalid_or_boolean_scores(self):
        for score in (0, 6, True, 2.5):
            self.data["topics"]["retry-storm"]["history"][0]["score"] = score
            self.check_invalid()

    def test_invalid_date(self):
        self.data["topics"]["retry-storm"]["next_review"] = "2026-02-30"
        self.check_invalid()

    def test_duplicate_assessment_id(self):
        history = self.data["topics"]["retry-storm"]["history"]
        history.append({**history[0], "kind": "review", "provisional": False})
        self.check_invalid()

    def test_chronology(self):
        history = self.data["topics"]["retry-storm"]["history"]
        history.append({**history[0], "id": "review", "date": "2026-12-24",
                        "kind": "review", "provisional": False})
        self.check_invalid()

    def test_no_fabricated_review(self):
        history = self.data["topics"]["retry-storm"]["history"]
        history.append({**history[0], "id": "review", "kind": "review"})
        self.check_invalid()

    def test_orphan(self):
        (self.root / "_backend/test.md").unlink()
        self.check_invalid()

    def test_duplicate_topic_link(self):
        (self.root / "_backend/duplicate.md").write_text(
            "---\nlearning_id: retry-storm\n---\n", encoding="utf-8")
        self.check_invalid()

    def test_duplicate_json_key(self):
        (self.root / "_data/learning.json").write_text(
            '{"schema_version":1,"schema_version":1,"topics":{}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.root)


if __name__ == "__main__":
    unittest.main()
