## 1.0.1 — 2026-12-19

- Added an uninstall path for the Skill: `scripts/uninstall_skill.py` (preview by default, `--yes`, `--root`, `--json`) validates the `necrodancer-modding` frontmatter name, refuses when the current directory is inside the target, and removes the whole skill directory. READMEs point CLI-managed installs to `npx skills remove necrodancer-modding -y` (with `-g` for user installs).
- Updated the READMEs' stale NecroMCP counts from 50/51 to the current 79 tools across six families, documented v1.0.1's 109 tests, uninstall helpers and 15-module whitelist boundary, and added a concise Uninstall section to the NecroMCP reference.
- Snapshot is now NecroMCP v1.0.1; reference page refreshed (size and SHA-256 updated); no tool definition changed.

## 1.0.0 — 2026-12-19

- NecroMCP reference and snapshot now cover v1.0.0. No tool changes: still 79 `nd_*` tools, 104 tests, 66-line main.lua + 18 inert modules.
- **Runtime permission correction:** the default 4.2.1 whitelist is insufficient for NecroMCP. Added the audited 15-module requirement, `scriptBlacklist` precedence, the tested machine’s wildcard configuration caveat, and the `std.getfenv` / `core.StandardLibrary` explanation to the NecroMCP reference, Lua topic, troubleshooting table and SKILL router. The public READMEs, agent playbooks and tool references were corrected the same day.

# Changelog

**English** · [简体中文](CHANGELOGS.zh-CN.md)

This repository is the public GitHub distribution of the NecroDancer Modding Skill. The runtime package lives in [skills/necrodancer-modding/](skills/necrodancer-modding/); these notes describe releases of the whole skill and its evidence base.

## 0.21.0 — 2026-12-19

- NecroMCP reference and snapshot now cover v0.7.0: 79 `nd_*` tools (13 core + 27 API-family + 9 read-only diagnostics + 2 gated DebugCommand + 21 schema/world/menu/soundtrack/Lua + 7 scenario/reload/event-trace), 104 tests, 66-line main.lua + 18 inert modules (19 Lua files).
- Added detail for enum accepted_names/preview_values, event-handler mod filtering, scenario spawn/goto_level/select_character/time_scale (lobby next-run selection only), nd_reload_mod and live load report, and bounded nd_trace_events. Live evidence includes one getfenv-based reload success and trace start/read/since_seq/limit/clear/stop; boundaries remain omitted-events all trace, active profiler/replay and rare errors.
- v0.6.0 were the 21 schema/world/menu/soundtrack/Lua tools, 99 tests and 72 total at that time.

## 0.20.0 — 2026-12-19

- NecroMCP reference and snapshot updated for v0.6.0: 21 new schema/world/menu/soundtrack/Lua tools (72 total), 99 tests, 59-line main + 15 inert modules. The reference documents live fixes to run_lua's std environment, enum discovery via loadedScripts, and the faster default get_entity result (component names only; component/include_fields for fields).

## 0.19.0 — 2026-12-19

- NecroMCP reference and snapshot now cover v0.5.0: 51 `nd_*` tools (13 core + 27 API-family + 9 read-only diagnostics + 2 gated DebugCommand tools), 11 named `nd_act` tokens (the separate bomb tool is removed), variable-radius/projected `nd_get_view`, and 91 tests. Live evidence covers view options, beat-windowed right movement and bomb, the 48-name builtin command listing after one fix, print output, and an unknown-command error; other action tokens were accepted only.
- Repo language convention standardized: `README.zh-CN.md`, `CONTRIBUTING.zh-CN.md`, root `CHANGELOGS.md`/`CHANGELOGS.zh-CN.md`; version badges removed from the READMEs and new banner/mark assets added.

## 0.18.0 — 2026-12-19

- NecroMCP documentation and references now describe v0.4.0: 50 `nd_*` tools (14 core + 27 API-family + 9 read-only diagnostics), 87 unit tests. The nine diagnostics were called in a live paused local single-player run and fixed after two test→fix rounds; profiler was empty (logging off) and replay inactive. The 27 API-family tools remain source/unit/synthetic only.
- New diagnostics: `nd_get_debug_state`, `nd_get_performance`, `nd_get_profiler`, `nd_get_state_control`, `nd_get_window_state`, `nd_get_input_state`, `nd_get_sync_state`, `nd_get_replay_state`, and `nd_read_log_tail`.
- Added `docs/v04-tool-families.md` (and Chinese mirror), updated the protocol addendum, agent playbook, snapshot page hash/bytes, and gateway docs; SKILL.md route now names 50 `nd_*` tools.

## 0.17.0 — 2026-12-19

- NecroMCP documentation and interface references now describe v0.3.0: 41 `nd_*` tools (14 core + 27 API-family tools), including the breaking prefix rename and the new source-reviewed families. Only the core tools were live-tested.
- Optimized the stdlib Python lookup helpers (lazy imports, precomputed document search text, faster dump-name enumeration, fewer allocations in wiki search); command-line output and indexes are unchanged.
- Updated companion references, snapshot hashes and cross-links for the v0.3.0 surface.

## 0.16.0 — 2026-12-19

- Added the **default determinism contract**: unless the user explicitly waives it, gameplay-affecting changes must preserve frame-synchronized multiplayer and replay behavior.
- Added a source-cited **desync checklist** distilled from yuka's 2023-04-29 field notes and integrated her community guide (Glowy Skeleton, schema/filter markers, `customAnimation`, turn processing, debugging notes) into the community-guide digest; snapshot provenance and hashes updated.
- Contribution policy clarified: this skill repository welcomes corrections, new references, new standalone skills and pull requests. NecroMCP is separately maintained and does not accept pull requests.
- Documentation checked and revalidated for this snapshot.

## 0.15.0 — 2026-12-18

- Added the runtime-facing references/necrodancer-mcp.md: accepted NecroMCP v0.2.0 interface (14 tools), pause-safe loop, failure handling, architecture and scope limits; added a SKILL.md route and snapshot metadata.
- Public repository restructured: runtime skill moved to skills/necrodancer-modding/, detailed English/Chinese README, licence, changelog, contributor notes.
- Last validator at this snapshot: 79 Markdown files in the working tree, 77 skill Markdown files, 773 links, 0 broken; 13 Python scripts parse; description 491/500 chars; 56 topics covered.

## 0.14.0 — 2026-12-18

- Path-first onboarding: SKILL.md begins with source.py where; no machine paths are shipped.
- Moved maintainer-only handbooks out of the runtime skill into the private project AGENTS.md.
- Added official-developer mod studies for Drift, HyperRando and RC; official-mod example notes now appear on 28 topic pages.

## 0.13.0 — 2026-12-18

- Per-machine path discovery in source.py: environment override → saved cache → discovery of user-data folders, Steam libraries, appmanifest_247080.acf, game exe and log.
- Removed the tracked local_paths.json; where --write now writes a gitignored cache.

## 0.12.0 — 2026-12-18

- Added the reference category index and the first git repository snapshot.
- Clarified the rule: extend an existing documentation owner before adding a new file.

## 0.11.0 — 2026-12-18

- Integrated field feedback from Aftertone: settings/component pitfalls, code templates, preflight_mod.py and enable_diagnostic.py.
- Added static validation against a known-bad fixture.

## 0.10.0 and earlier — 2026-12-18

- Completed the 56-topic wiki-derived map (all topics source-cited).
- Added the official-certified wiki snapshot (2,283 pages), category index, section-level lookups and two community-guide digests.
- Built the four offline lookup layers, the path helpers, the item recipe and the filesystem skill layout.

> Counts may change as documentation is added. The authoritative snapshot metadata is [skills/necrodancer-modding/data/snapshot.json](skills/necrodancer-modding/data/snapshot.json).