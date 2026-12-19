# Contributing

**English** · [简体中文](CONTRIBUTING.zh-CN.md)

Thanks for helping make agent-assisted NecroDancer modding more accurate. This is a documentation-and-data skill, so the most valuable contribution is usually a **precise correction with a source**, not more prose.

## Report a problem

Open an issue with:

- the exact file path and line or section, e.g. `skills/necrodancer-modding/references/topics/items.md` `Some heading`;
- the game/Synchrony version (the snapshot is v4.2.1-b5713);
- what you expected and what the manual, Lua source or an actual run shows;
- a log line, screenshot or a minimal reproduction if this is a live-test result.

One issue can contain several claims; please split them into a numbered list so each can be verified separately.

## Pull requests

- **Fix the right owner.** Read SKILL.md first, then the relevant reference. Extend an existing section rather than adding another top-level file. System knowledge belongs in the topic pages.
- **Do not invent API names.** Link a docs page/section or a Lua path with line numbers. If you could not verify it, say so with the label `user-reported-unverified`.
- **Keep the evidence label honest:** `game-observed` needs a log, screenshot or reproducible run; `source-reviewed` needs a citation; "the link works" is not a gameplay test.
- **Do not paste huge documents or raw dumps** into Markdown. Add a locator to the right data layer and use the scripts.
- **Do not include a machine path** or `local_paths.json`. Paths are discovered with `python "$skill/scripts/source.py" where`.
- **Documentation language:** English is the working language for references; pair the public project README/contribution docs with Simplified Chinese where practical.
- Avoid changing the snapshot archives unless you also update `data/snapshot.json` (counts, hashes, dates) and the corresponding provenance note.

## New skills and larger contributions

New standalone skills are welcome in this repository. Put each one at `skills/<kebab-case-name>/SKILL.md` with its own references and scripts. Say when the skill should load, which game/Synchrony versions it targets, where its evidence comes from and what it explicitly does not cover. Add it to both README language maps and, if practical, provide English and Simplified Chinese notes.

Keep the existing skill focused. A general NecroDancer tip belongs in its existing topic page, not a duplicate second skill. For a new skill or a substantial change, an issue or draft PR describing the task, sources and validation is welcome before the wording is polished.

## Checks before opening a PR

From the repository root, run:

~~~bash
python skills/necrodancer-modding/scripts/topic_audit.py
python skills/necrodancer-modding/scripts/source.py where
~~~

If you changed the topic map, also check that the 56 pages still exist and that each page's frontmatter matches `data/topic_map.json`. Check every relative link you added. The private maintainer validation suite is not shipped in the skill; the public check above is the baseline, not a promise of complete verification.

If your change adds a new top-level reference, update:

1. the task router in `skills/necrodancer-modding/SKILL.md` (one line, not a paragraph of detail);
2. the public documentation map in both `README.md` and `README.zh-CN.md`;
3. counts/hashes in `data/snapshot.json` if the snapshot changed.

## Style

Keep pages scannable: one topic per paragraph, exact commands in fenced code blocks, citations as path:line, open questions explicit. Do not downgrade an unknown to a confident claim to make a page look complete.

By contributing you agree that your original contribution is released under the repository's WTFPL licence; quoted upstream material keeps its own attribution (see the README's Licence and attribution section).