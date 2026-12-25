"""Smoke-check Jekyll output against assessment metadata and baseurl."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = set()
        self.review_dates = []
        self.points = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("a", "link", "script"):
            self.links.append(attrs.get("href", attrs.get("src", "")))
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if "data-review-date" in attrs:
            self.review_dates.append(attrs["data-review-date"])
        if tag == "circle" and "learning-point" in attrs.get("class", ""):
            self.points += 1


def check():
    topics = json.loads((ROOT / "_data/learning.json").read_text(encoding="utf-8"))["topics"]
    dashboard = Page(SITE / "learning/index.html")
    home = Page(SITE / "index.html")
    assert "/TIL/learning/" in home.links, "Missing dashboard link"
    assert "learning-due-count" in dashboard.ids, "Missing dashboard KPI"
    assert "/TIL/assets/css/learning.css" in dashboard.links
    assert "/TIL/assets/js/learning.js" in dashboard.links
    assert sorted(dashboard.review_dates) == sorted(
        t["next_review"] for t in topics.values() if t["next_review"]
    ), "Schedule rows mismatch"
    assert dashboard.points == sum(sum(e["total"] is not None for e in t["history"]) for t in topics.values()), "Complete history marks mismatch"
    assert "learning-average" in dashboard.ids
    content = (SITE / "learning/index.html").read_text(encoding="utf-8")
    average_match = re.search(r'<strong id="learning-average">([^<]+)', content)
    assert average_match, "Missing average text"
    complete_latest = [t["history"][-1]["total"] for t in topics.values()
                       if t["history"] and t["history"][-1]["total"] is not None]
    if complete_latest:
        assert abs(float(average_match.group(1)) - sum(complete_latest) / len(complete_latest)) <= 0.051
    else:
        assert average_match.group(1) == "—", "Unverified average must be absent"
    if any(t["legacy_history"] for t in topics.values()):
        assert "참고용 · 환산 제외" in content
    for t in topics.values():
        for e in t["history"]:
            if e["total"] is None:
                assert f'{e["earned"]}/{e["assessed_max"]}' in content
                assert "부분 평가" in content
            else:
                assert f'{e["total"]}/100' in content
    for url in set(dashboard.links + home.links):
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path.startswith("/TIL/"):
            continue
        rel = unquote(parts.path.removeprefix("/TIL/"))
        target = SITE / rel
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), f"Broken internal link: {url}"
    print("Jekyll dashboard and baseurl links OK")


if __name__ == "__main__":
    check()
