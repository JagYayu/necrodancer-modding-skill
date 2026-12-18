# Official-mod architecture studies — Marukyu

**Snapshot:** Synchrony v4.2.1-b5713, studied 2026-12-18. **Evidence level: static source review only** — the code was read in full; no game run, no multiplayer test, no internet. New in v0.14.0 as a new knowledge category.

These are three different architectures by Marukyu (the user supplied these as official-developer examples). Each page is a curated map of the code, with anchors and limits; the unedited research records live outside the skill in `research/official-mod-studies/`. Original copies (`official-mods/drift_io_5935529-110-6j9h`, `official-mods/hyperrando_io_2217612-132-8ghb`, `official-mods/rc_io_4427032-100-1amc`) were removed after the study. File paths in code spans are relative to each original mod root; `dump:` prefixes refer to the decompiled game Lua.

| Study | What it is | Read when you need… |
|---|---|---|
| [Drift](drift.md) — v1.1.0, `Drift` | Pseudo-real-time car player: local tick integrator; three shared turn actions; unreliable cosmetic network packets | real-time feel inside a turn game, `registerSystemAction` queues, custom input time, replay/rollback pitfalls, state split |
| [HyperRando](hyperrando.md) — v1.3.2, `HyperRando` | Self-gated entity-schema randomizer: seeding, recursive prototype merging, invariant repair, watchdogs | changing many entity prototypes safely, RNG channels, ordered schema hooks, settings → reload, defensive caps |
| [RC](rc.md) — v1.0.0, `RC` | In-engine conference talk staged as a local presentation mode: step timeline, rich text overlay, camera/vision tricks; the networking story is narrative only | multi-file UI/animation scheduling, text overlays, mode bootstrap, rollback design history (NOT a netcode library) |

## How to read this category

- **Read a study only after a matching task appears**, then open one linked topic page for the verified API contract. These pages are **source-reviewed architecture examples**, not general API documentation.
- **Nothing here is game-observed.** All Multiplayer/replay/desync/performance statements are untested. Do not promote a claim to “verified” without a log or screenshot.
- **Do not copy internal-looking tricks into production without re-checking them against the current dump**: e.g. RC uses raw vertex-buffer edits, re-entrant rendering, event custom names and `ev.message[5]`; Drift copies a whole Synchrony renderer; HyperRando depends on hook order and schema shapes.

## Shared lessons worth internalising

1. **Auto-load means top-level side effects happen broadly.** `api.scriptPath=""` + `autoLoad` loads every `.lua` (paths `scripts/system/mod/ModScriptProvider.lua:75-93,130-147`; `scripts/core/ScriptLoader.lua:111-113,472-489`). Module boundaries must therefore guard both requires and global event registrations. HyperRando's helper modules `HyperFixes.lua` and `HyperSafety.lua` patch unconditionally; RC's lobby rewrite and some schema hooks are not mode-gated. A settings enum's “Nothing” value is not proof that the mod does nothing.
2. **Use existing hook stages and order keys, not a parallel scheduler.** Examples: HyperRando pre/post at enemy order `randomizer`/`postProcess` (`HyperRando.lua:346-352,819-948`) and item `common`/`itemBans`; RC builds two declared event buses with `orderedSelector` / `enumSelector` (`RCStep.lua:65-126`); Drift registers its own tick at order `input`, seq −1 (`Drift.lua:770`) and its `clientAddInput` at order `beatmap`, seq 1 (`:1179-1185`). Order keys come from the engine (`EntityGenerator.lua:9-43`; `Tick.lua:59-71`); sequence only orders inside a bucket.
3. **Choose an explicit consistency boundary.** Drift's per-tick physics writes only private `cars`, then emits small primitive `Drift_M/O/F` actions whose callbacks run in `turn` (`Drift.lua:640-719,770-788`). HyperRando mutates entity prototypes during schema load, resets a name-seeded RNG, and repairs invariants. RC keeps declarative text records in snapshot variables but fade/render caches in `script.persist` (`RCText.lua:33-46`). Ask: what state must be replayed/synchronised, and what is visual-only?
4. **Mutation needs repair and budgets.** HyperRando pairs recursive merging with `addMissingComponents` / `fairAndBalanced` / `fixErrors` / `components.registerDependency`, plus caps (100 spawns/name/level, per-turn 500 casts / 5000 damage events, boss anti-softlock at 50/100 turns, third parry allowed only twice). Treat these numbers as case-study choices and test equivalents, not engine rules.
5. **Talk prose is not a contract.** RC presents actual Synchrony networking history, but the mod has no socket/host/join/late-join code: its Server/Client figures are shrines. Its networking page (`chapter/RC12LateJoin.lua`, `RC13Desync.lua`) is disabled with `do return end`. Verify design history against current docs/Lua before relying on it.
6. **Feature gates leak; document what is actually gated.** HyperRando: `HyperFixes.lua` and `HyperSafety.lua` have no `hyperRando` reference; core overrides such as `screenFlashGlobal` are unconditional. RC: lobby rewrite (`RCLevel.lua:54-102`), `setSlimeDirection` removal, global `RC_ref` component. Drift: camera/visual overrides aren't gameplay but must clean up on unload (`:1286-1290`). Grep for registrations outside `isActive` before claiming off is off.

## Task-oriented routes from the studies to the topic owners

| Need | Study section | Topic owner |
|---|---|---|
| Where in the event order can a schema hook run? | [HyperRando hooks](hyperrando.md), [RC step clock](rc.md) | [Events](../topics/technical-concepts/events.md), [Timing](../topics/technical-concepts/timing.md) |
| Seed/prototype reload/settings binding | HyperRando settings, RNG channel | [Settings](../topics/technical-concepts/settings.md), [Synchronization](../topics/technical-concepts/synchronization.md) |
| Real-time loop + queued custom commands | Drift tick loop and `Drift_M/O/F` | [Timing](../topics/technical-concepts/timing.md), [Actions](../topics/technical-concepts/actions.md), [Input](../topics/technical-concepts/input.md) |
| Fast client-to-server-only visual state | Drift unreliable broadcast | [Networking](../topics/technical-concepts/networking.md), [Replays](../topics/technical-concepts/replays.md) |
| Snapshot/rollback-safe animation & SFX | RC talk-level claims | [Animations](../topics/technical-concepts/animations.md), [Audio](../topics/technical-concepts/audio.md), [Synchronization](../topics/technical-concepts/synchronization.md) |
| Rich UI overlays, camera, full vision | RC `RCText` / `RCVision` | [Rendering](../topics/technical-concepts/rendering.md), [HUD](../topics/technical-concepts/hud.md), [Perspective](../topics/game-mechanics/perspective.md) |
| Randomize enemy/item traits without pools | HyperRando merging and repairs | [Enemies](../topics/game-content/enemies.md), [Items](../topics/game-content/items.md), [Spells](../topics/game-content/spells.md), [Bosses](../topics/game-content/bosses.md) |

## Provenance and caveats

- Source review details: RC — 30 Lua files / 6,857 lines, 62 files, includes a 24.2 MB `stream.ogv`; HyperRando — 8 files / 2,242 Lua lines; Drift — 2 Lua files / 1,418 lines plus assets. Each report lists exact anchors line by line.
- **No source file was executed or observed.** Treat every “proven”, “proved by reading” phrase as static reasoning. A page's “do-not-claim” list is part of its evidence boundary.
- Useful official-style samples show *how to organise* a larger mod; they are not blessed templates. Check actual API docs (`docs.py`), signatures (`source.py sig`), and run the game (`tail_log.py`, debug console) before shipping anything based on them.
- Incoming facts: if you later receive corrections, re-verify and edit the closest study + topic owner, not an unrelated new note. Maintainer map and intake workflow live in the workspace `AGENTS.md` (not shipped).

Related routers: [Topic index](../topic-index.md) · [Technical concepts](../technical-concepts.md) · [Start here](../start-here.md)