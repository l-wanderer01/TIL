import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from validate_learning import validate

from validate_learning import RUBRIC

def event(kind="post_learning", event_id="v2-first", date="2026-12-25", partial=False):
    scores = dict(RUBRIC)
    scores["definition"] = 0
    if partial:
        scores = {key: (0 if key == "definition" else None) for key in RUBRIC}
    earned = sum(value for value in scores.values() if value is not None)
    coverage = sum(RUBRIC[key] for key, value in scores.items() if value is not None)
    return {"id": event_id, "date": date, "kind": kind, "scores": scores,
            "evidence": {key: ("Verified criterion." if value is not None else None)
                         for key, value in scores.items()},
            "earned": earned, "assessed_max": coverage, "total": earned if coverage == 100 else None,
            "note": "Public technical summary."}

BASE = {"schema_version": 2, "topics": {"retry-storm": {
    "next_review": "2026-12-26",
    "legacy_history": [{"id": "legacy-initial", "date": "2026-12-25", "score": 2,
                        "kind": "initial", "provisional": True, "note": "Historical."}],
    "history": []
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

    @property
    def history(self):
        return self.data["topics"]["retry-storm"]["history"]

    def test_valid_legacy_only(self):
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_valid_unmeasured(self):
        self.data["topics"]["retry-storm"]["legacy_history"] = []
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_valid_partial_zero_and_complete(self):
        self.history.extend([event("initial", "first", partial=True),
                             event("post_learning", "post"),
                             event("review", "review", "2026-12-26")])
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_valid_missing_initial(self):
        self.history.append(event())
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_valid_complete_zero(self):
        entry = event()
        entry["scores"] = dict.fromkeys(RUBRIC, 0)
        entry["earned"] = entry["total"] = 0
        self.history.append(entry)
        self.write()
        self.assertEqual(validate(self.root), 1)

    def test_invalid_or_boolean_scores(self):
        for score in (-1, 21, True, 2.5):
            entry = event()
            entry["scores"]["definition"] = score
            self.history[:] = [entry]
            self.check_invalid()

    def test_partial_total_forbidden(self):
        entry = event(partial=True)
        entry["total"] = 0
        self.history.append(entry)
        self.check_invalid()

    def test_complete_total_must_match(self):
        entry = event()
        entry["total"] = None
        self.history.append(entry)
        self.check_invalid()

    def test_coverage_must_match(self):
        entry = event(partial=True)
        entry["assessed_max"] = 100
        self.history.append(entry)
        self.check_invalid()

    def test_earned_must_match(self):
        entry = event()
        entry["earned"] = 100
        self.history.append(entry)
        self.check_invalid()

    def test_evidence_required(self):
        entry = event()
        entry["evidence"]["definition"] = None
        self.history.append(entry)
        self.check_invalid()

    def test_unevaluated_evidence_must_be_null(self):
        entry = event(partial=True)
        entry["evidence"]["mechanism"] = "Not assessed."
        self.history.append(entry)
        self.check_invalid()

    def test_no_all_null_event(self):
        entry = event(partial=True)
        entry["scores"]["definition"] = None
        entry["evidence"]["definition"] = None
        entry["assessed_max"] = 0
        self.history.append(entry)
        self.check_invalid()

    def test_invalid_date(self):
        self.data["topics"]["retry-storm"]["next_review"] = "2026-02-30"
        self.check_invalid()

    def test_duplicate_assessment_id(self):
        self.history.extend([event(), event("review")])
        self.check_invalid()

    def test_duplicate_legacy_id(self):
        self.history.append(event(event_id="legacy-initial"))
        self.check_invalid()

    def test_chronology(self):
        self.history.extend([event(), event("review", "review", "2026-12-24")])
        self.check_invalid()

    def test_initial_cannot_be_rewritten(self):
        self.history.extend([event("initial", "initial"), event("initial", "initial-2")])
        self.check_invalid()

    def test_unknown_kind(self):
        self.history.append(event("other"))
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
            '{"schema_version":2,"schema_version":2,"topics":{}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.root)


if __name__ == "__main__":
    unittest.main()
