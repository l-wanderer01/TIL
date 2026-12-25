#!/usr/bin/env python3
"""Validate the public assessment data and its one-to-one links to TIL posts."""
import json
import re
from datetime import date
from pathlib import Path

from generate_readme import CATEGORY_DIRS, parse_front_matter, REPO_ROOT

TOPIC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
EVENT_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key}")
        obj[key] = value
    return obj


def iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"Invalid ISO date: {value!r}")
    return date.fromisoformat(value)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root=REPO_ROOT):
    with (root / "_data/learning.json").open(encoding="utf-8") as f:
        data = json.load(f, object_pairs_hook=strict_object)
    require(isinstance(data, dict) and set(data) == {"schema_version", "topics"}
            and type(data["schema_version"]) is int and data["schema_version"] == 1,
            "Unsupported learning schema")
    topics = data["topics"]
    require(isinstance(topics, dict), "topics must be an object")
    links = {}
    for folder in CATEGORY_DIRS:
        for path in (root / folder).glob("*.md"):
            fields = parse_front_matter(path.read_text(encoding="utf-8"))
            if "learning_id" not in fields:
                continue
            topic_id = fields["learning_id"]
            require(bool(TOPIC_ID.fullmatch(topic_id)), f"Invalid learning_id in {path.name}")
            require(topic_id not in links, f"Duplicate learning_id: {topic_id}")
            require(topic_id in topics, f"No metadata for {topic_id}")
            links[topic_id] = path
    require(set(links) == set(topics), f"Metadata without a matching article: {set(topics) - set(links)}")

    for topic_id, topic in topics.items():
        require(isinstance(topic, dict) and set(topic) == {"next_review", "history"},
                f"{topic_id}: unexpected topic fields")
        review = topic["next_review"]
        review_day = iso_date(review) if review is not None else None
        history = topic["history"]
        require(isinstance(history, list), f"{topic_id}: history must be an array")
        seen, previous_day = set(), None
        for i, event in enumerate(history):
            require(isinstance(event, dict) and set(event) == {
                "id", "date", "score", "kind", "provisional", "note"
            }, f"{topic_id}: unexpected assessment fields")
            event_id = event["id"]
            require(isinstance(event_id, str) and bool(EVENT_ID.fullmatch(event_id))
                    and event_id not in seen, f"{topic_id}: invalid/duplicate event id")
            seen.add(event_id)
            day = iso_date(event["date"])
            require(previous_day is None or day >= previous_day, f"{topic_id}: history must be chronological")
            previous_day = day
            require(type(event["score"]) is int and 1 <= event["score"] <= 5,
                    f"{topic_id}: score must be integer 1–5")
            require(type(event["provisional"]) is bool, f"{topic_id}: provisional must be boolean")
            require(event["kind"] == ("initial" if i == 0 else "review"),
                    f"{topic_id}: first assessment must be initial, later assessments review")
            require(not (event["kind"] == "review" and event["provisional"]),
                    f"{topic_id}: review requires an actual user answer")
            require(isinstance(event["note"], str) and bool(event["note"].strip())
                    and len(event["note"]) <= 300, f"{topic_id}: concise public evidence required")
        require(review_day is None or previous_day is None or review_day >= previous_day,
                f"{topic_id}: next_review predates last assessment")
    return len(topics)


if __name__ == "__main__":
    try:
        print(f"Validated {validate()} learning topics")
    except (ValueError, OSError) as error:
        raise SystemExit(f"Learning validation failed: {error}")
