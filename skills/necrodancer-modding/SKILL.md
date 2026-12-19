---
name: necrodancer-modding
description: "Use for Crypt of the NecroDancer / Synchrony modding (v4.2.1-b5713): build or debug mods, add items, hook events, inspect components/APIs, and verify changes. Ships 4 offline layers (clean API manual, Lua signature cards, searchable dump, 2,283-page official-certified wiki dictionary), a tested item recipe, 56-topic map, Marukyu mod studies, NecroMCP usage, live-install/log helpers and verification recipe. Triggers on NecroDancer, Synchrony, 节奏地牢, mod.json, necro.game.*, customEntities."
---

# NecroDancer modding — four-layer, source-grounded skill

**Scope:** Crypt of the NecroDancer with Synchrony, snapshot **v4.2.1-b5713** (2026-12-18). Do not trust model recall for API names, component fields, event names or defaults: look them up. The skill is offline.

> **Default determinism contract:** unless the user explicitly waives it, every gameplay-affecting change must preserve deterministic multiplayer and replay behavior. NecroDancer is frame-synchronized with rollback: use snapshotted state, game RNG, ordered iteration and in-turn mutation. Start with [the desync checklist](references/topics/technical-concepts/synchronization.md#desync-checklist--yukas-field-notes-2023-04-29).

## START HERE — run path discovery first

**Before the first source, install, or log command, run this once from the skill root:**

```text
python "$skill/scripts/source.py" where
```

`$skill` is the folder containing this `SKILL.md` (the `resourceBase` / `<skill_resources>` path returned by the `skill` tool). No machine-specific path is shipped. `source.py where` auto-discovers `dump`, `mods`, `log` and `gameExe` on this machine (environment override → saved cache → discovery) and shows exactly what is in use; when no local dump exists, `python "$skill/scripts/source.py" fetch-dump` downloads the optional read-only dump zip from the GitHub release; source lookups then use it automatically. Optional: `python "$skill/scripts/source.py" where --write` saves the four resolved paths to the gitignored `local_paths.json` next to this file. If `where` reports `[MISSING]`, read the `Portable paths and overrides` section of `references/start-here.md` — do not guess a path.

## Read path (progressive disclosure)

1. **Every task:** run `source.py where` above, then read [references/start-here.md](references/start-here.md) — lookup commands, path discovery, truth hierarchy and citations.
2. Then read only the reference matching the job:

| Task | Read |
|---|---|
| Add a new item (first recipe) | [references/new-item.md](references/new-item.md) |
| End-to-end modding walkthrough, handler-order/filter rules, components, RNG, enemy patterns, lobbies | [references/modding-walkthrough.md](references/modding-walkthrough.md) |
| Paint/recolor custom weapon-shape sprites using the split-template workflow | [references/weapon-template-sprites.md](references/weapon-template-sprites.md) |
| Understand item lifecycle, schema hooks, or an item function’s arguments (Marukyu guide) | [references/item-lifecycle.md](references/item-lifecycle.md) |
| Look up real Lua signatures quickly | [references/signature-cards.md](references/signature-cards.md) |
| Write or modify Lua / event handlers | [references/scripting-contract.md](references/scripting-contract.md) |
| Find a module, component, or call chain | [references/source-map.md](references/source-map.md) |
| Edit while the game is running; read its log | [references/live-reload.md](references/live-reload.md) |
| Read or act in a live local single-player run via NecroMCP (state/view options, pause-safe steps, path/move, inventory, 11 named actions or action_id, settings, gated DebugCommand, 27 API-family tools, 9 read-only diagnostics, schema/world/menu/Lua tools, scenario/reload/event-trace tools) | [references/necrodancer-mcp.md](references/necrodancer-mcp.md) |
| Something fails, or you need a test recipe | [references/troubleshooting.md](references/troubleshooting.md) |
| Any gameplay-affecting change, co-op/replay review, or suspected desync | [references/topics/technical-concepts/synchronization.md](references/topics/technical-concepts/synchronization.md) — default determinism contract + yuka field checklist |
| Before saving: settings/component static checks, persistence, evidence levels | [references/preflight.md](references/preflight.md) → `scripts/preflight_mod.py`, `scripts/enable_diagnostic.py` |
| Find a topic’s home, or see what is (not) covered yet | [references/topic-index.md](references/topic-index.md) |
| Work on a system-level topic (settings, input, actions, replay, audio, rendering, networking…) | [references/technical-concepts.md](references/technical-concepts.md) → the linked topic page |
| Look up game lore, enemy/item mechanics, or terminology (official-certified wiki) | [references/wiki.md](references/wiki.md) → scripts/wiki.py |
| Study a larger Marukyu mod's architecture (schema randomizer, UI talk, real-time car) | [references/official-mod-studies/index.md](references/official-mod-studies/index.md) — start with its comparison table |

The 56-topic reference map is a **router, not evidence**: every topic now has a source-cited **covered** page (v0.10.0; see [references/topic-index.md](references/topic-index.md) and [references/technical-concepts.md](references/technical-concepts.md)). Each page keeps its own evidence boundary and Open questions; use its docs/Lua/wiki locators and say when you have not verified a detail.
Official-mod architecture studies are static code review only (no game run): HyperRando schema hooks, RC's in-engine talk and overlays, Drift's turn-action-bound car physics. They are architecture leads, not API contracts; verify exact API use in the topic pages and the dump.

**NecroMCP (optional live-run bridge):** when the host exposes the 79 `nd_*` MCP tools (NecroMCP v1.0.1, 109 tests; uninstall helpers included; old `necrodancer_*` names are gone; its 15-module runtime whitelist prerequisite is in the reference), use [references/necrodancer-mcp.md](references/necrodancer-mcp.md) for the safe loop, radius/view options, 11 `nd_act` tokens plus `action_id`, gated DebugCommand/Lua/menu tools, schema/world/entity/enum/soundtrack tools, the 7 v0.7 scenario/reload/event-trace tools, diagnostics and the exact evidence boundary. The v0.6 and v0.7 additions were called live at least once; the 27 API-family tools are not all live-tested; profiler-active/replay-active branches remain source/unit only. `nd_scenario_select_character` changes the lobby next-run choice, not the active actor; `nd_reload_mod` needs paused state and is not transactional. It is local single-player only; no multiplayer/replay claim; no dedicated start-run tool; timeout does not mean retry. Read the reference before calling any live action.


Community guides are distilled into [modding-walkthrough.md](references/modding-walkthrough.md) — Danizk0's mod.io guide and yuka's Google Docs guide linked from the official docs — and [weapon-template-sprites.md](references/weapon-template-sprites.md) — DoubleStar. They carry exact applicability notes and corrections from a docs/Lua spot-check, not a full game test; treat the guide as a lead and cite the linked docs/source for API claims.

## Four lookup layers (use only the layer you need)

| Layer | Best for | Query |
|---|---|---|
| **1. Clean API manual** — full converted pages + 7,945-entry search index | documented names, signatures, type/field tables, enum values | `docs.py search "symbol"` → follow its `read:` hint, or `docs.py lookup "symbol"` → `docs.py toc <page>` → `docs.py show <page> --section "<heading>"` (a page path ending in `/` can still print the clean full page) |
| **2. Lua signature cards** — 10,521 source-cited definitions | checking arity and finding the implementation file/line | `source.py sig "<regex>"` |
| **3. Full dump** — 3,102 extracted files in an optional release zip; a local dir is preferred when present | reading behavior, defaults, callers, bundled mod examples, assets | `source.py search`, `source.py show`; `source.py extract <dir>` only for deep browsing |
| **4. Official-certified wiki dictionary** — 2,283 pages + 503 alias mappings, 77-category index | gameplay mechanics, lore, terminology, item/enemy notes, index navigation; use docs/Lua for exact API contracts | `wiki.py lookup "<title/alias>"` → `wiki.py toc "<title>"` → `wiki.py show "<title>" --section "<heading>"`; `wiki.py search "<regex>"` prints a section hint; `wiki.py category <name>` |

**Cheap lookup loop (v0.8):** resolve → locate → read one slice. If you know a title or symbol, try `wiki.py lookup "<title or alias>"` or `docs.py lookup "<symbol>"` before full-text search. Run `wiki.py toc "<title>"` or `docs.py toc "<page>"` for headings, then `show ... --section "<heading>"`; a search hit also prints a suggested section and an exact `read:` command. `--section` includes descendant subsections and lists ambiguous matches. Do not print an 80 KB page when one section answers the question.

The manual proves the contract, the Lua shows behavior (and may expose more), and a game run is the final oracle. The official-certified wiki is a dated first-hand snapshot (2026-12-18): trust its gameplay content for mechanics, lore, terminology and leads; use the docs manual/Lua for exact API fields and signatures. The complete official **Synchrony API Documentation Overview** is included in the docs cache: open it only when needed with `docs.py show overview/`. Do not dump whole files or the archive into context.

## Working loop (small change: keep it cheap)

1. **Narrow the slice and write down one observable outcome.** Ask only for a genuinely missing choice; otherwise choose the smallest defensible slice and proceed.
2. **Look up exact names once.** `docs.py search "<symbol>"` → follow its `read:` hint (or `docs.py toc` → `show --section`). Then check the generated signature: `source.py sig "<function>"` and, for a non-obvious call, `source.py show <path> --start <line> --lines 30`. **Compare the argument count and the one-table shape before writing the call.** Example: `customEntities.extend(parameters)` takes ONE table; calling it with three arguments is wrong. If a manual heading has no body, its description may be missing from the generated page — go to the Lua source, do not invent fields.
3. **Build the vertical slice.** For a data-only item use CustomEntities + built-in components first. Keep the first version small enough to load and test.
4. **Preflight before saving.** Run `python scripts/preflight_mod.py <moddir> --strict` (settings registration binding, final component names, resource paths) plus JSON validity and the signature check. No invented fields. It is text-level only; it cannot run your Lua. See [references/preflight.md](references/preflight.md).
5. **Install for the user by default when they asked for a working mod.** Keep the source in the workspace deliverable; then run `python scripts/install_mod.py <moddir>` to copy it to the real live mods folder (it enumerates `<mods>/<namespace>/`). It refuses to overwrite different existing content unless `--force`, which first makes a timestamped backup. After a fresh install the user must enable it in **Customize → Mods**; then read the log with `tail_log.py`. Only stop at "deliverable only" when the user explicitly asks for that.
6. **Verify at the agreed level.** Read the log for mount/registration/script errors; use the debug console only when permitted and appropriate. Keep the levels separate: source-reviewed → preflight → installed → loaded this boot → UI-confirmed → gameplay-confirmed. A live reload is not persistence: fully exit, relaunch and run `python scripts/enable_diagnostic.py <ModName>` before claiming the mod stays enabled. Do not claim subjective effects you did not observe.
7. **Record the lesson.** Save symptom, evidence, fix and unresolved question in the project MODLOG/notes. Do not rewrite the shared skill references unless the user asks for a skill-maintenance pass.

## Budget and stop conditions (default for a small data-only item)

- **Lookups:** at most ~2 doc queries + 2 signature/source lookups before the first write. Then write.
- **One change, one check.** Do not build a Lua mock framework, install parsers/test packages, or create multiple harnesses for a simple item; the game log and one in-game observation are the useful oracle. No pip install unless the user asks for deeper testing.
- **Timebox:** if ~5 minutes pass without a new fact or observation, stop and ask one concrete question (or report the blocker). Do not keep retrying UI details.
- **3-strike / budget rule:** the same failure three times, or two verification passes with no observed progress → stop, summarize exact evidence, change approach or report blocker. Never burn 500 seconds silently.

## Non-negotiables

- **Determinism by default.** Frame-synchronized simulation + rollback: unless the user explicitly waives determinism, every gameplay-affecting change must remain deterministic in multiplayer and replays. Snapshot state, use the game RNG, order iteration, and mutate gameplay only in-turn. Use the [synchronization desync checklist](references/topics/technical-concepts/synchronization.md) before changing gameplay logic.
- **Evidence order:** official API contract → decompiled Lua → actual game run. Cite e.g. `modules/necro.game.data.CustomEntities/` or `scripts/necro/game/data/CustomEntities.lua:48-110`; never cite a file you did not read.
- **Snapshot bound.** 4.2.1-b5713. There is **no C++ engine source**; binding headers are not implementation. If the installed version differs, say so and re-check.
- **Load-time rule.** At top level you may initialize locals, `require`, read static module members and register handlers; do not access ECS/schema/live gameplay state or fire events there. See scripting-contract.md.
- **Namespace rule.** Mod directory and `mod.json` namespace must match; bare custom names are auto-prefixed with `<Namespace>_`. Do not double-prefix. See scripting-contract.md.
- **Wiki is official-certified first-hand evidence** (user-confirmed 2026-12-18). A 2,283-page snapshot + full 77-category index are bundled (see [references/wiki.md](references/wiki.md)); cite the page URL. For exact Synchrony API names/signatures, docs + Lua remain the contract; if they conflict, show both.
- **Never invent an API, field, enum or event param.** Search; if empty, say so and inspect another source.

## Quick retrieval

Use any Python 3; all scripts are standard-library only. `$skill` is this folder. Set `$py` to any Python 3 (Windows hint in start-here.md). **Run the path check first:**

```text
python "$skill/scripts/source.py" where                                # FIRST — before any lookup, install or log command
python "$skill/scripts/docs.py" search "itemPoolChest" --limit 8
python "$skill/scripts/docs.py" show "modules/necro.game.data.CustomEntities/"
python "$skill/scripts/docs.py" show "overview/"
python "$skill/scripts/docs.py" toc "modules/necro.game.item.ItemGeneration/" --grep "Pool"
python "$skill/scripts/docs.py" show "modules/necro.game.item.ItemGeneration/" --section "ItemGeneration.Pool" --max-chars 1600
python "$skill/scripts/wiki.py" lookup "king conga"
python "$skill/scripts/wiki.py" toc "Sub-beat timing" --grep trapdoor
python "$skill/scripts/wiki.py" show "Sub-beat timing" --section "Trapdoors as Aria/Coda + Food"
python "$skill/scripts/wiki.py" search "King Conga" --limit 5
python "$skill/scripts/wiki.py" show "NecroDancer Wiki:About"
python "$skill/scripts/source.py" sig customEntities
python "$skill/scripts/source.py" search "itemHealOnLevelChange" --scope scripts --limit 20
python "$skill/scripts/source.py" show scripts/necro/game/data/CustomEntities.lua --start 48 --lines 60
python "$skill/scripts/install_mod.py" deliverable/MyMod --dry-run
python "$skill/scripts/tail_log.py" --lines 30 --pattern "MyMod|error" --timeout 60
python "$skill/scripts/preflight_mod.py" deliverable/MyMod --strict
python "$skill/scripts/enable_diagnostic.py" MyMod
```

`source.py where` is the required path check (first command above); it shows the auto-discovered paths and which source is in use. If the machine has no dump, run `python "$skill/scripts/source.py" fetch-dump` once; `source.py` then reads the read-only zip automatically. Paths are auto-discovered per machine; `where --write` optionally caches the four resolved paths in a gitignored `local_paths.json`.
