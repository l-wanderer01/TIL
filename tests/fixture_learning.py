"""Inject synthetic assessment data for the CI-only rendered-site regression test."""
import json
from pathlib import Path
from test_learning import event

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "_data/learning.json"
data = json.loads(path.read_text(encoding="utf-8"))
data["topics"]["retry-storm"]["history"] = [
    event("initial", "fixture-initial", partial=True),
    event("post_learning", "fixture-post"),
    event("review", "fixture-review", "2026-12-26", partial=True),
]
zero = event("post_learning", "fixture-complete")
zero["scores"] = dict.fromkeys(zero["scores"], 0)
zero["earned"] = zero["total"] = 0
data["topics"]["rdbms-nosql"]["history"] = [zero]
for topic_id in ("retry-storm", "rdbms-nosql"):
    data["topics"][topic_id]["next_review"] = "2026-12-26"
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
