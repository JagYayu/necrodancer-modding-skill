#!/usr/bin/env python3
"""Validate the NecroDancer modding reference-topic map (stdlib only).

Usage: python scripts/topic_audit.py
Checks vocab sizes, unique slugs, one stub per topic, frontmatter agreement,
topic-index links, and seed reference paths. Exit code 1 on any error.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "data" / "topic_map.json"
INDEX_PATH = ROOT / "references" / "topic-index.md"
TOPICS_DIR = ROOT / "references" / "topics"
EXPECTED_GROUP_COUNTS = {
    "game-content": 9,
    "game-mechanics": 20,
    "technical-concepts": 27,
}
REQUIRED_KEYS = ("topic", "title", "group", "coverage")


def fail(message: str) -> None:
    print(f"FAIL {message}")


def parse_frontmatter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fields = {}
            for line in lines[1:i]:
                if not line.strip():
                    continue
                key, sep, value = line.partition(":")
                if not sep:
                    return None
                fields[key.strip()] = value.strip()
            return fields
    return None


def main() -> int:
    errors = []
    if not MAP_PATH.is_file():
        print(f"FAIL missing {MAP_PATH}")
        return 1
    data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    groups = data.get("groups", [])
    legend = data.get("coverageLegend", {})
    all_topics = []
    seen_slugs = set()
    seen_titles = set()
    group_ids = set()

    for group in groups:
        gid = group.get("id", "")
        group_ids.add(gid)
        topics = group.get("topics", [])
        expected = EXPECTED_GROUP_COUNTS.get(gid)
        if expected is None:
            errors.append(f"unexpected group id {gid!r}")
        elif len(topics) != expected:
            errors.append(f"{gid}: {len(topics)} topics, expected {expected}")
        for topic in topics:
            slug = topic.get("slug", "")
            title = topic.get("title", "")
            cov = topic.get("coverage", "")
            if not slug or not title:
                errors.append(f"{gid}: missing slug or title: {title!r}")
            if slug in seen_slugs:
                errors.append(f"duplicate slug {slug!r}")
            if title in seen_titles:
                errors.append(f"duplicate title {title!r}")
            seen_slugs.add(slug)
            seen_titles.add(title)
            if cov not in legend:
                errors.append(f"{title}: unknown coverage {cov!r}")
            for ref in topic.get("seed_refs", []):
                if not (ROOT / "references" / ref).is_file():
                    errors.append(f"{title}: missing seed reference {ref!r}")
            all_topics.append((gid, group.get("title", ""), topic))

    if len(groups) != 3 or group_ids != set(EXPECTED_GROUP_COUNTS):
        errors.append(f"group ids {sorted(group_ids)!r} != expected three")
    if len(all_topics) != 56:
        errors.append(f"total topics {len(all_topics)} != 56")

    index_text = INDEX_PATH.read_text(encoding="utf-8") if INDEX_PATH.is_file() else ""
    if not index_text:
        errors.append("missing references/topic-index.md")
    if not (TOPICS_DIR / "_template.md").is_file():
        errors.append("missing references/topics/_template.md")

    for gid, gtitle, topic in all_topics:
        slug = topic["slug"]
        title = topic["title"]
        path = TOPICS_DIR / gid / f"{slug}.md"
        if not path.is_file():
            errors.append(f"{title}: missing stub {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        if fm is None:
            errors.append(f"{title}: missing/invalid frontmatter")
        else:
            missing = [key for key in REQUIRED_KEYS if key not in fm]
            if missing:
                errors.append(f"{title}: frontmatter missing {missing}")
            else:
                for key, expected in (("topic", slug), ("title", title), ("group", gid), ("coverage", topic["coverage"])):
                    if fm[key] != expected:
                        errors.append(f"{title}: frontmatter {key}={fm[key]!r}, expected {expected!r}")
        if f"# {title}" not in text.splitlines():
            errors.append(f"{title}: missing H1 '# {title}'")
        rel = f"topics/{gid}/{slug}.md"
        if rel not in index_text:
            errors.append(f"{title}: not linked from topic-index.md ({rel})")

    counts = {key: sum(1 for _, _, t in all_topics if t.get("coverage") == key) for key in legend}
    print(f"topic map: {len(groups)} groups / {len(all_topics)} topics / " +
          " / ".join(f"{gid}={sum(1 for a,_,_ in all_topics if a==gid)}" for gid in EXPECTED_GROUP_COUNTS))
    print("coverage: " + ", ".join(f"{key}={counts[key]}" for key in legend))
    if errors:
        for err in errors:
            fail(err)
        print(f"FAILED: {len(errors)} issue(s)")
        return 1
    print("PASS 56/56 topic stubs and frontmatter match data/topic_map.json")
    print(f"PASS topic-index links and {sum(len(t.get('seed_refs', [])) for _,_,t in all_topics)} seed-reference records resolve")
    print(f"PASS template exists: {TOPICS_DIR / '_template.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
