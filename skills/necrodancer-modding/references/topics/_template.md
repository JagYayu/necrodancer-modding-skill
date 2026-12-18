---
topic: <slug>
title: <Title>
group: <group-id>
coverage: partial
---

# <Title>

**Coverage:** partial · **Group:** <group-id> · **Snapshot:** v4.2.1-b5713

> Copy this file to `references/topics/<group-id>/<slug>.md` (or edit its planned stub), then replace every placeholder. Keep claims short and cited. Never leave a claim unverified in the present tense.

## What this covers

- Scope: ...
- Use it when: ...
- Related topics: ...

## Verified notes

Each claim names its evidence and verification level. Use one bullet per useful fact.

- **<claim>** — docs: `<location>`; source: `scripts/...lua:line-line`; status: source-reviewed / game-observed (date).
- **<claim>** — a manual heading without body is not a contract: read the implementation; if still unknown, mark **unverified** and explain the gap.

## How to do it

1. ...
2. ...

## Minimal example

Use only code/fields/properties you looked up. State whether it was run in the game.

## Pitfalls and review checks

- ...

## Open questions

- ...

## Sources read

- Manual: ...
- Lua: ...
- Game log / observation: ...

---

Fill the YAML header at the top (topic, title, group, coverage), remove placeholder wording, update `data/topic_map.json`, then run `python scripts/topic_audit.py`.
