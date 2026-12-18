# NecroDancer modding topic map

> **This is the topic map and router, not API evidence.** It mirrors the 56 labels of the NecroDancer Wiki **Modding** navigation supplied by the user on 2026-12-18 (developer Marukyu’s planned wiki handbook). The labels are copied verbatim from that message; the general wiki snapshot later bundled in v0.6 ([wiki.md](wiki.md)) does not by itself validate this taxonomy. Snapshot target: **v4.2.1-b5713**.

## Coverage states

| State | Meaning |
|---|---|
| **planned** | A reserved slot exists. No verified notes here yet — do not cite it. |
| **seeded** | Links to verified starter material elsewhere in `references/`; still not full coverage. |
| **partial** | This page has some source-cited notes and known gaps. |
| **covered** | Maintained topic page covers this taxonomy entry for the current snapshot. |

**Now (v0.10.0):** 56 slots = 9 Game content + 20 Game mechanics + 27 Technical concepts. Coverage: **covered 56** · planned 0 · seeded 0 · partial 0.

**v0.10.0 full pass:** every topic now has a source-cited **covered** page for this snapshot. Technical concepts start at [technical-concepts.md](technical-concepts.md) (5 clusters, lookup seeds, evidence boundary); content and mechanics pages are linked directly below. Page-level **Open questions** are still part of the evidence boundary: covered means the entry has a maintained overview, not that every corner was read or game-tested.

## How to use this map

1. Find the task’s label below and open its topic page.
2. Treat its **Open questions** and evidence boundary as part of the page. If a detail is unresolved, use the four-layer lookup in [start-here.md](start-here.md) (including the official-certified wiki dictionary); ask the user (a 3-year modder) one concrete question if a domain decision depends on it.
3. Page `coverage` is a navigation/coverage label, not API evidence. Use the page links; do not treat a covered page as proof that every corner was read or game-tested.

## Reading order

1. **Technical foundations:** [Lua](topics/technical-concepts/lua.md), [Entities](topics/technical-concepts/entities.md), [Components](topics/technical-concepts/components.md), [Events](topics/technical-concepts/events.md), [Filters](topics/technical-concepts/filters.md), [Debugging](topics/technical-concepts/debugging.md). Start from [technical-concepts.md](technical-concepts.md).
2. **Authoring content:** [Characters](topics/game-content/characters.md) → [Spells](topics/game-content/spells.md) → [Enemies](topics/game-content/enemies.md) → [Bosses](topics/game-content/bosses.md) → [Shrines](topics/game-content/shrines.md) → [Traps](topics/game-content/traps.md) → [Tiles](topics/game-content/tiles.md) → [Zones](topics/game-content/zones.md); read [Items](topics/game-content/items.md) and [Item pools](topics/game-mechanics/item-pools.md) alongside the item recipes.
3. **Rules and mechanics:** [Movement](topics/game-mechanics/movement.md), [Damage](topics/game-mechanics/damage.md), [Attackability](topics/game-mechanics/attackability.md), [Collision](topics/game-mechanics/collision.md), [Teams](topics/game-mechanics/teams.md), [Kill credit](topics/game-mechanics/kill-credit.md), [Activation](topics/game-mechanics/activation.md), [Tangibility](topics/game-mechanics/tangibility.md), [Visibility](topics/game-mechanics/visibility.md), [Lighting](topics/game-mechanics/lighting.md), [Perspective](topics/game-mechanics/perspective.md), [Segments](topics/game-mechanics/segments.md), [Status effects](topics/game-mechanics/status-effects.md), [Spectating](topics/game-mechanics/spectating.md), [Tempo changes](topics/game-mechanics/tempo-changes.md), [Level completion](topics/game-mechanics/level-completion.md), [Item bans](topics/game-mechanics/item-bans.md), [Level generation](topics/game-mechanics/level-generation.md), [Extra modes](topics/game-mechanics/extra-modes.md).
4. **Presentation and tooling:** [HUD](topics/technical-concepts/hud.md), [Menus](topics/technical-concepts/menus.md), [Audio](topics/technical-concepts/audio.md), [Rendering](topics/technical-concepts/rendering.md), [Animations](topics/technical-concepts/animations.md), [Level editor](topics/technical-concepts/level-editor.md); then [Timing](topics/technical-concepts/timing.md), [Input](topics/technical-concepts/input.md), [Actions](topics/technical-concepts/actions.md), [Beatmap](topics/technical-concepts/beatmap.md), [Run summary](topics/technical-concepts/run-summary.md), [Replays](topics/technical-concepts/replays.md), [Instant replays](topics/technical-concepts/instant-replays.md), [Fast forward](topics/technical-concepts/fast-forward.md).
5. **Advanced systems:** [Settings](topics/technical-concepts/settings.md), [Enumerations](topics/technical-concepts/enumerations.md), [Multiplayer](topics/technical-concepts/multiplayer.md), [Networking](topics/technical-concepts/networking.md), [Synchronization](topics/technical-concepts/synchronization.md), [Multi-room servers](topics/technical-concepts/multi-room-servers.md), [Interoperability](topics/technical-concepts/interoperability.md).

Treat every topic page’s **Open questions** as part of its evidence boundary; never treat a covered page as a licence to invent an API name.

## Game content (9)

| Topic | Coverage | Seed references |
|---|---|---|
| [Characters](topics/game-content/characters.md) | covered |  |
| [Items](topics/game-content/items.md) | covered | [new-item.md](new-item.md), [item-lifecycle.md](item-lifecycle.md)  |
| [Spells](topics/game-content/spells.md) | covered |  |
| [Enemies](topics/game-content/enemies.md) | covered |  |
| [Bosses](topics/game-content/bosses.md) | covered |  |
| [Shrines](topics/game-content/shrines.md) | covered |  |
| [Traps](topics/game-content/traps.md) | covered |  |
| [Tiles](topics/game-content/tiles.md) | covered |  |
| [Zones](topics/game-content/zones.md) | covered |  |

## Game mechanics (20)

| Topic | Coverage | Seed references |
|---|---|---|
| [Movement](topics/game-mechanics/movement.md) | covered |  |
| [Damage](topics/game-mechanics/damage.md) | covered |  |
| [Attackability](topics/game-mechanics/attackability.md) | covered |  |
| [Teams](topics/game-mechanics/teams.md) | covered |  |
| [Collision](topics/game-mechanics/collision.md) | covered |  |
| [Kill credit](topics/game-mechanics/kill-credit.md) | covered |  |
| [Activation](topics/game-mechanics/activation.md) | covered |  |
| [Tangibility](topics/game-mechanics/tangibility.md) | covered |  |
| [Visibility](topics/game-mechanics/visibility.md) | covered |  |
| [Lighting](topics/game-mechanics/lighting.md) | covered |  |
| [Perspective](topics/game-mechanics/perspective.md) | covered |  |
| [Segments](topics/game-mechanics/segments.md) | covered |  |
| [Status effects](topics/game-mechanics/status-effects.md) | covered |  |
| [Spectating](topics/game-mechanics/spectating.md) | covered |  |
| [Tempo changes](topics/game-mechanics/tempo-changes.md) | covered |  |
| [Level completion](topics/game-mechanics/level-completion.md) | covered |  |
| [Item pools](topics/game-mechanics/item-pools.md) | covered | [new-item.md](new-item.md)  |
| [Item bans](topics/game-mechanics/item-bans.md) | covered |  |
| [Level generation](topics/game-mechanics/level-generation.md) | covered |  |
| [Extra modes](topics/game-mechanics/extra-modes.md) | covered |  |

## Technical concepts (27)

| Topic | Coverage | Seed references |
|---|---|---|
| [Lua](topics/technical-concepts/lua.md) | covered | [scripting-contract.md](scripting-contract.md)  |
| [Entities](topics/technical-concepts/entities.md) | covered | [scripting-contract.md](scripting-contract.md)  |
| [Components](topics/technical-concepts/components.md) | covered | [scripting-contract.md](scripting-contract.md)  |
| [Events](topics/technical-concepts/events.md) | covered | [scripting-contract.md](scripting-contract.md)  |
| [Settings](topics/technical-concepts/settings.md) | covered |  |
| [Enumerations](topics/technical-concepts/enumerations.md) | covered |  |
| [HUD](topics/technical-concepts/hud.md) | covered |  |
| [Menus](topics/technical-concepts/menus.md) | covered |  |
| [Level editor](topics/technical-concepts/level-editor.md) | covered |  |
| [Multiplayer](topics/technical-concepts/multiplayer.md) | covered |  |
| [Networking](topics/technical-concepts/networking.md) | covered |  |
| [Synchronization](topics/technical-concepts/synchronization.md) | covered |  |
| [Input](topics/technical-concepts/input.md) | covered |  |
| [Actions](topics/technical-concepts/actions.md) | covered |  |
| [Beatmap](topics/technical-concepts/beatmap.md) | covered |  |
| [Run summary](topics/technical-concepts/run-summary.md) | covered |  |
| [Replays](topics/technical-concepts/replays.md) | covered |  |
| [Instant replays](topics/technical-concepts/instant-replays.md) | covered |  |
| [Fast forward](topics/technical-concepts/fast-forward.md) | covered |  |
| [Multi-room servers](topics/technical-concepts/multi-room-servers.md) | covered |  |
| [Timing](topics/technical-concepts/timing.md) | covered |  |
| [Audio](topics/technical-concepts/audio.md) | covered |  |
| [Rendering](topics/technical-concepts/rendering.md) | covered |  |
| [Animations](topics/technical-concepts/animations.md) | covered |  |
| [Filters](topics/technical-concepts/filters.md) | covered | [scripting-contract.md](scripting-contract.md)  |
| [Interoperability](topics/technical-concepts/interoperability.md) | covered |  |
| [Debugging](topics/technical-concepts/debugging.md) | covered | [troubleshooting.md](troubleshooting.md), [live-reload.md](live-reload.md)  |

