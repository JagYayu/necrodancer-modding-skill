# Technical concepts — cluster map and research entry

**Snapshot:** v4.2.1-b5713 (2026-12-18) · **State:** all 27 Technical concepts topics now have source-cited **covered** pages for this snapshot (v0.10.0 full pass). Each page records its own evidence boundary and Open questions.

This is a **router and lookup guide**, not API evidence. Each page below records what the official API manual and/or the decompiled Lua establish, with anchors, caveats and open questions. When a page has no answer, use the lookup commands here and read the cited page/source again rather than guessing.

## How to use this cluster

1. Find the cluster and topic below; open that single page (progressive disclosure).
2. Check its **Coverage** and **Open questions** before promising an outcome.
3. Use the three lookup layers from [start-here.md](start-here.md):
   - docs.py search "<symbol>" → docs.py show "<location>" for the contract;
   - source.py sig "<regex>" → source.py show <path> --start <line> --lines 40 for implementation;
   - live log / game observation is the final oracle only where actually tested.
4. If the page does not settle the question, follow its lookup seeds and evidence boundary; do not guess.

**Evidence boundary for this pass:** no new live-game test was run for these 27 pages. "source-reviewed" means the Lua/doc was read for this snapshot; "documented" means only the generated API page was available. The official docs frequently list a signature with no body — then the source is the next stop. Exact missing coverage is listed under Open questions.

## Cluster 1 — core scripting and data model

| Topic | Use for | Query seeds |
|---|---|---|
| [Lua](topics/technical-concepts/lua.md) | load time, module globals, script.persist, reload | docs show overview/; search "script.persist" |
| [Entities](topics/technical-concepts/entities.md) | wrappers, ids, lookup, lifetimes | docs show modules/system.game.Entities/; search Entities.getEntityByID |
| [Components](topics/technical-concepts/components.md) | component names, fields, schema data | docs search "itemAttackDamageIncrease"; source.py sig itemAttackDamageIncrease |
| [Events](topics/technical-concepts/events.md) | add, selector types, ordering, firing, overrides | docs list events; show events/turn/ |
| [Filters](topics/technical-concepts/filters.md) | filter="component", enum key, object/holder events | docs show overview/; search "filtering" |
| [Enumerations](topics/technical-concepts/enumerations.md) | enum values, extension, bitmask helpers | docs show modules/system.utils.Enum/; search Action.Direction |
| [Settings](topics/technical-concepts/settings.md) | shared/user/overridable settings, layers, UI visibility | docs show modules/necro.config.Settings/; source.py sig settingsStorage |

## Cluster 2 — gameplay flow and timing

| Topic | Use for | Query seeds |
|---|---|---|
| [Input](topics/technical-concepts/input.md) | raw keys, input lock, input buffer, Input.add | docs show modules/necro.client.Input/; search InputLock |
| [Actions](topics/technical-concepts/actions.md) | Action enums, CustomActions, client action buffer | docs show modules/necro.game.system.Action/; search CustomActions.registerAction |
| [Timing](topics/technical-concepts/timing.md) | turnID, scaled/raw time, Delay, Timer | docs show modules/necro.cycles.Turn/; source.py sig "turn.getTurnTimestamp" |
| [Beatmap](topics/technical-concepts/beatmap.md) | rhythm thresholds, beat helpers; client-local only | docs show modules/necro.audio.Beatmap/; search "getMusicBeat" |

## Cluster 3 — presentation, UI and tooling

| Topic | Use for | Query seeds |
|---|---|---|
| [Rendering](topics/technical-concepts/rendering.md) | render buffers, camera, UI text, DrawUtils | docs show modules/necro.render.Render/; search "Buffer" |
| [HUD](topics/technical-concepts/hud.md) | HUD.draw*, layouts, render HUD handlers | docs show modules/necro.render.hud.HUD/; source.py sig "HUD.drawText" |
| [Menus](topics/technical-concepts/menus.md) | event.menu descriptors, menu.open, actions | docs show modules/necro.menu.Menu/; search "event.menu" |
| [Audio](topics/technical-concepts/audio.md) | Sound, Music, channels, dedupe, music time | docs show modules/necro.audio.Sound/; search "Sound.playUI" |
| [Animations](topics/technical-concepts/animations.md) | AnimationTimer, MoveAnimations, animation components | docs show necro.render.AnimationTimer/; search "MoveAnimations" |
| [Level editor](topics/technical-concepts/level-editor.md) | NecroEdit bundled mod (source-only; no docs page) | source.py show mods/NecroEdit/NecroEdit.lua --start 16 --lines 45 |
| [Debugging](topics/technical-concepts/debugging.md) | debug console, F1 overlay, debug commands | docs show modules/necro.debug.DebugEval/; search "spawn" |

## Cluster 4 — run records and playback

| Topic | Use for | Query seeds |
|---|---|---|
| [Run summary](topics/technical-concepts/run-summary.md) | completion records, global/player summary helpers | docs show modules/necro.client.RunSummary/; search "getGlobalSummary" |
| [Replays](topics/technical-concepts/replays.md) | saved replays, recorder/player/controls | docs show modules/necro.client.replay.Replay/; search "SaveTrigger" |
| [Instant replays](topics/technical-concepts/instant-replays.md) | death/cutscene instant replay (not saved replay) | docs show modules/necro.client.replay.InstantReplay/; search "instantenabled" |
| [Fast forward](topics/technical-concepts/fast-forward.md) | catch-up/skip state after network stalls | docs show modules/necro.client.FastForward/; source.py show scripts/necro/client/FastForward.lua |

## Cluster 5 — online and interoperability

| Topic | Use for | Query seeds |
|---|---|---|
| [Multiplayer](topics/technical-concepts/multiplayer.md) | PlayerList, player attributes, lobby state | docs show modules/necro.client.PlayerList/; search "PlayerAttribute" |
| [Networking](topics/technical-concepts/networking.md) | Netplay enums, message types, version helpers | docs show modules/necro.network.Netplay/; search "Netplay.MessageType" |
| [Synchronization](topics/technical-concepts/synchronization.md) | determinism, snapshots, rollback, safe mutation | docs show overview/; search "snapshot.levelVariable" |
| [Multi-room servers](topics/technical-concepts/multi-room-servers.md) | server room registry and Room attributes | docs show modules/necro.server.ServerRooms/; source.py show scripts/necro/server/ServerRooms.lua |
| [Interoperability](topics/technical-concepts/interoperability.md) | namespacing, ordering, optional intermod integration | docs show modules/system.mod.ModLoader/; search "ScriptMetaInfo.prefixWithNamespace" |

## Suggested reading order and gaps

1. **Core first:** Lua → Events → Components/Entities → Filters → Enumerations → Settings.
2. **Then flow:** Actions → Timing → Input → Beatmap.
3. **Presentation/tooling:** HUD → Rendering → Animations → Audio → Menus → Debugging → Level editor.
4. **Record/playback:** Run summary → Replays → Instant replays → Fast forward.
5. **Online and cooperation:** Synchronization → Multiplayer → Networking → Multi-room servers → Interoperability.

**Evidence boundary for v0.10.0:** no new live tests were run for these 27 topics; there is no official docs page for NecroEdit; many low-level Netplay/socket functions are signature-only; several menu/animation/HUD helpers have names but no description body; and not every line of the large referenced modules was read. Before writing a new feature, check the topic page’s Open questions and the lookup named there. If the dump and docs do not settle a design question, ask the user (a 3-year NecroDancer modder) one concrete question instead of guessing.

## Related indexes

- [Topic index](topic-index.md) — all 56 topics, coverage state and the other domains.
- [Start here](start-here.md) — lookup tools, evidence rules, path discovery.
- [scripting-contract.md](scripting-contract.md) — the concise core rules you need before any hook.

---
*This overview is a navigation aid. Cite claims to the linked topic page's manual location or Lua path:line, not to this file.*
