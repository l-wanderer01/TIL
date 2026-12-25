#!/usr/bin/env python3
"""Validate the public assessment data and its one-to-one links to TIL posts."""
import json
import re
from datetime import date
from pathlib import Path

from generate_readme import CATEGORY_DIRS, parse_front_matter, REPO_ROOT

TOPIC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
RUBRIC = {"definition": 20, "mechanism": 25, "tradeoffs": 20, "application": 20, "communication": 15}
KINDS = {"initial", "post_learning", "review"}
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


def evidence_text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 300


def check_event(event, fields, seen, previous_day, topic_id):
    require(isinstance(event, dict) and set(event) == fields,
            f"{topic_id}: unexpected assessment fields")
    event_id = event["id"]
    require(isinstance(event_id, str) and bool(EVENT_ID.fullmatch(event_id))
            and event_id not in seen, f"{topic_id}: invalid/duplicate event id")
    seen.add(event_id)
    day = iso_date(event["date"])
    require(previous_day is None or day >= previous_day,
            f"{topic_id}: history must be chronological")
    require(evidence_text(event["note"]), f"{topic_id}: concise public evidence required")
    return day


def validate(root=REPO_ROOT):
    with (root / "_data/learning.json").open(encoding="utf-8") as f:
        data = json.load(f, object_pairs_hook=strict_object)
    require(isinstance(data, dict) and set(data) == {"schema_version", "topics"}
            and type(data["schema_version"]) is int and data["schema_version"] == 2,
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
        require(isinstance(topic, dict) and set(topic) == {"next_review", "history", "legacy_history"},
                f"{topic_id}: unexpected topic fields")
        review = topic["next_review"]
        review_day = iso_date(review) if review is not None else None
        history, legacy = topic["history"], topic["legacy_history"]
        require(isinstance(history, list) and isinstance(legacy, list),
                f"{topic_id}: histories must be arrays")
        seen, previous_day = set(), None
        # Preserve the old scale as archival data; never count it as independent assessment.
        for i, event in enumerate(legacy):
            previous_day = check_event(event, {"id", "date", "score", "kind", "provisional", "note"},
                                       seen, previous_day, topic_id)
            require(type(event["score"]) is int and 1 <= event["score"] <= 5,
                    f"{topic_id}: invalid legacy score")
            require(type(event["provisional"]) is bool
                    and event["kind"] == ("initial" if i == 0 else "review")
                    and not (i > 0 and event["provisional"]),
                    f"{topic_id}: invalid legacy event")
        legacy_day = previous_day
        previous_day = None
        for i, event in enumerate(history):
            previous_day = check_event(event, {"id", "date", "kind", "scores", "evidence",
                                                "earned", "assessed_max", "total", "note"},
                                       seen, previous_day, topic_id)
            kind = event["kind"]
            require(isinstance(kind, str) and kind in KINDS and (kind != "initial" or i == 0),
                    f"{topic_id}: initial may occur only once and first")
            scores, evidence = event["scores"], event["evidence"]
            require(isinstance(scores, dict) and set(scores) == set(RUBRIC)
                    and isinstance(evidence, dict) and set(evidence) == set(RUBRIC),
                    f"{topic_id}: rubric keys must match")
            earned = assessed_max = 0
            for key, maximum in RUBRIC.items():
                score, reason = scores[key], evidence[key]
                if score is None:
                    require(reason is None, f"{topic_id}: unevaluated {key} evidence must be null")
                    continue
                require(type(score) is int and 0 <= score <= maximum and evidence_text(reason),
                        f"{topic_id}: invalid score or missing evidence for {key}")
                earned += score
                assessed_max += maximum
            require(assessed_max > 0, f"{topic_id}: no verified criteria; do not create an event")
            require(type(event["earned"]) is int and event["earned"] == earned
                    and type(event["assessed_max"]) is int and event["assessed_max"] == assessed_max,
                    f"{topic_id}: incorrect earned/assessed_max")
            if assessed_max == 100:
                require(type(event["total"]) is int and event["total"] == earned,
                        f"{topic_id}: complete assessment requires correct total")
            else:
                require(event["total"] is None, f"{topic_id}: partial assessment total must be null")
        last_day = max((day for day in (legacy_day, previous_day) if day is not None), default=None)
        require(review_day is None or last_day is None or review_day >= last_day,
                f"{topic_id}: next_review predates last assessment")
    return len(topics)


if __name__ == "__main__":
    try:
        print(f"Validated {validate()} learning topics")
    except (ValueError, OSError) as error:
        raise SystemExit(f"Learning validation failed: {error}")
