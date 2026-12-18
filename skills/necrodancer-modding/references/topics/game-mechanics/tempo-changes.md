---
topic: tempo-changes
title: Tempo changes
group: game-mechanics
coverage: covered
---
# Tempo changes

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The three different “speed” mechanisms that are easy to mix up: `necro.audio.TimeScale` regions used by tempo traps, the `RhythmMode` setting (`No Beat`, `Double Tempo`, `Irregular Rhythm`), and the room-level `TEMPO_MULTIPLIER` used by replay/debug tooling. Related: [Timing](../technical-concepts/timing.md), [Audio](../technical-concepts/audio.md), [Replays](../technical-concepts/replays.md), [Extra modes](../game-mechanics/extra-modes.md), [Item bans](../game-mechanics/item-bans.md).

## Verified notes

- **TimeScale API (docs).** `necro.audio.TimeScale` exposes `getTimeAndScale(rawTime)`, `getRawTimeForScaledTime(scaledTime)`, `addRegion(startTime, duration, scale, fadeInTime, fadeOutTime)`, `addInfiniteRegion(startTime, scale, fadeInTime)`, `removeRegion(regionID)`, `makeRegionInfinite(regionID)`, `isValidRegion(regionID)`, `getRegionIDs()`, `getRegion(regionID)`, `getScalePoints()` and `reset()` (docs: `modules/necro.audio.TimeScale/`).
- **State and limits (source).** Regions and scale points are per-level snapshot variables: `nextRegionID` (1), `scaleRegions` and `scalePoints` (starting with the point at raw time 0) (`scripts/necro/audio/TimeScale.lua:26-30`). The scale is clamped between `timeScaleMin = 0.125` and `timeScaleMax = 4`, or 8 when `gameMod.isPermissive()` (`34-35`). A scale point multiplies `lerp(1, region.scale, fadeFactor)` over the regions that affect it and clamps the product (`67-80`). `getTimeAndScale` returns `(scaledTime, scale)`; `getRawTimeForScaledTime` is the inverse (`162-179`).
- **Region geometry (source).** `addRegion` advances the region ID counter, clamps `startTime` to 0 and each fade to at least the minimum duration, forces `duration >= fadeIn + fadeOut + minimumDuration`, and treats a nil duration as infinite; it then inserts the region and recomputes the scale points (`TimeScale.lua:199-218`). `addInfiniteRegion` is the shorthand for infinite regions (`220-222`); `removeRegion` deletes by ID (`224-240`); `makeRegionInfinite` lifts the end (`242-253`); `getRegion` returns a `fastCopy` (`263-265`); `reset` reinitialises the maps and points (`271-277`). The unit of `rawTime` is the game's raw turn timestamp domain; the trap code passes `turn.getRawTimestamp()` as `startTime` and a `map.getBeatAt(...)` result as `duration` (`scripts/necro/game/trap/TrapTimeScale.lua:38-68`).
- **Tempo trap data (docs + source).** `TrapComponents.trapModifyMusicSpeed` has `factor` (default 1), `duration` (0), `fadeIn` (0), `fadeOut` (0) and `region` (0) and is documented as “Modifies the music's playback speed for a limited amount of time” (docs: `components/necro.game.data.component.level.TrapComponents/#comp-trapModifyMusicSpeed`). `scripts/necro/game/data/trap/TempoTrap.lua` registers it with `duration=16`, `fadeIn=2`, `fadeOut=0.5` and the trap's `timeScale` (`7-42`); `TempoDownTrap` (id 6) uses factor `0.875` (`slowdowntrap`) and `TempoUpTrap` (id 7) factor `1.125` (`speeduptrap`) (`44-55`).
- **What a trigger does (source).** On `event.trapTrigger` at the `timeScale` order and `trapModifyMusicSpeed` filter, `TrapTimeScale.lua:38-68`: does nothing if `region ~= 0`; refuses if the victim has an item matching `itemMusicChangeImmunity` via `affectorItem.getItem`; computes `speed = rhythm.getEffectiveSpeed(playerID) or 1`; starts at `turn.getRawTimestamp()`; sets `duration = map.getBeatAt(math.floor(attr.duration * attr.factor / speed))`; and stores `timeScale.addRegion(startTime, duration, attr.factor, attr.fadeIn, attr.fadeOut)` in `attr.region`. `event.turn` clears an expired region when the turn time passes its end (`11-24`); the sprite frame is driven by whether `region ~= 0` (`25-37`); when the trap entity dies, `makeRegionInfinite` makes its region permanent for that level (`69-76`). `TempoTrap` does not modify the action speed of entities directly; its region is consumed by the time-scale readers.
- **Room-level multiplier is a different system.** `scripts/necro/client/Room.lua:37-41` has `getTempoMultiplier()` reading `netplay.RoomAttribute.TEMPO_MULTIPLIER` (1 when absent). `Room.setAttribute` is host-only and sends a reliable room attribute update (`Room.lua:27-35`); the value resets when entering the lobby (`54-58`) and defaults to 1 in `Netplay.lua:143`. It is set by `ReplayControls.lua:78`, `DebugCommands.timeScale:342`, and cleared in `GameSession.lua:274` unless the mode lifts it. Consumers include `Music.lua`, `AnimationTimer.lua` and `Vision.lua`. It gates the whole room's run speed, not a temporary music-speed region.
- **Rhythm modes (source).** `RhythmMode.Type` is `REGULAR`=0, `NO_BEAT`=1 (sets `rhythm.ignoreRhythm=true`), `DOUBLE_TEMPO`=2 (doubles `rhythm.subdivision`) and `IRREGULAR`=3 (sets `skipEveryNth=8`) (`scripts/necro/game/data/modifier/RhythmMode.lua:8-34`). The setting is `gameplay.modifiers.rhythm` (name “Rhythm”, default `REGULAR`, tagged `settings.Tag.ITEM_BAN`) (`35-43`); `objectUpdateRhythm` applies the selected function (`49-57`). `NO_BEAT` adds `itemBan.Type.GENERATION` to both `itemBanRhythmless` and `shrineBanRhythmless` (`59-72`); `DOUBLE_TEMPO` is `ExtraMode.Type.DOUBLE_TEMPO`=20 with key `gameplay.modifiers.rhythm` and `rhythmMode.Type.DOUBLE_TEMPO` (`scripts/necro/game/data/modifier/ExtraMode.lua:128-143`). `Irregular Rhythm` exists as a wiki heading but its mechanics were not read beyond `skipEveryNth=8` in source.
- **Wiki (wiki-only).** `Extra Modes` `Double Tempo Mode` says the character is sped up as if Bolt (a beat every half-beat as well as every full beat), stacks with Bolt/Coda to up to 4× (“Boltolt”), that holding a key gives constant input every beat for Bolt/Coda, and that the lobby shrine is the Shrine of Pace. Use this for the intended player experience only.

## How to do it

1. For a temporary global music-speed change, call `local id = TimeScale.addRegion(Turn.getRawTimestamp(), duration, scale, fadeIn, fadeOut)`. Keep `id` in a level-scoped variable or a component field so you can `TimeScale.removeRegion(id)` early; `addInfiniteRegion` covers a speed that never ends. A `scale` below 1 slows, above 1 speeds; values are clamped to the limits in `TimeScale.lua:34-35`.
2. For the standard trap behaviour, use `trapModifyMusicSpeed` on a trap entity: `{factor=0.5, duration=16, fadeIn=2, fadeOut=0.5}` has the exact field names of `TrapTimeScale.lua:38-68`. The engine's `trapTrigger` handler handles expansion, fade, expiry, stacking prevention (`region ~= 0`), the `itemMusicChangeImmunity` check and the death→infinite rule. You do not need to write another `addRegion` call unless your trigger semantics differ.
3. To shorten or cancel a live region, keep the returned ID and call `removeRegion(id)`; to make it last for the rest of the level call `makeRegionInfinite(id)`. `isValidRegion`/`getRegion` are read-only checks.
4. To change rhythm mode, use the `gameplay.modifiers.rhythm` setting (or `ExtraMode.setActive` for its lobby entry). Values and effects are in `RhythmMode.lua:8-43`. Do not duplicate its item-ban handling: adding `itemBanRhythmless` to a custom item is enough for `NO_BEAT` to filter it (`59-72`).
5. If you are changing the room multiplier (unlikely for a gameplay mod), use the room attribute API — only the host may set it (`Room.lua:27-35`). It is not a substitute for `TimeScale`, because its consumers and lifetime differ.

## Minimal example

```lua
local TimeScale = require "necro.audio.TimeScale"
local Turn = require "necro.cycles.Turn"

-- Source-inferred (not run-in-game): half-speed for four raw seconds,
-- fading over a quarter second at each edge.
local regionID = TimeScale.addRegion(Turn.getRawTimestamp(), 4, 0.5, 0.25, 0.25)

-- TimeScale.removeRegion(regionID)   -- optional early cancellation
-- TimeScale.makeRegionInfinite(regionID) -- extend for the level
```

## Pitfalls and review checks

- `TimeScale` regions are stored in `snapshot.levelVariable` (`TimeScale.lua:26-30`): they are part of the current level and do not survive a level change. Game-speed changes that must span levels need another owner.
- A second trigger while `attr.region ~= 0` is ignored by `TrapTimeScale.lua` (lines 38-68); it does not refresh the timer. Clear the field or wait for expiry if “refresh on re-trigger” is intended.
- `factor` is also the fade's target scale and the weighted duration denominator in the built-in handler; an unusual `factor` (0, negative, very large) is not validated by the trap code, only later clamped by `TimeScale`. Check the 0.125/4/8 bounds.
- `itemMusicChangeImmunity` is tested with `affectorItem.getItem` against the victim; if your new damage/trap path does not call the `trapTrigger` event with an affector item, the immunity does not apply.
- The `timeScaleMax` can be 8 under `gameMod.isPermissive()`; a test that relies on a 4× clamp may behave differently in that mode (`34-35`).
- The room `TEMPO_MULTIPLIER` is not a music-region scale. It is host-written, resets on lobby entry and is consumed by music, animation-timer and vision code. Mixing it into a trap implementation will not have the same scope. (`Room.lua:27-41,54-58`).
- `NO_BEAT` does not simply remove notes — it sets `ignoreRhythm` and injects `GENERATION`-level item bans (`RhythmMode.lua:59-72`). A mod that assumes beat timing still runs will be wrong under this mode.
- `settings.Tag.ITEM_BAN` on the rhythm setting means changing it participates in the item-ban cache invalidation path (`RhythmMode.lua:35-43`; `ItemBan.lua:233-238`). Reuse the setting rather than a private boolean if you want item-pool behaviour to follow.
- Do not confuse `RhythmMode.Type` enum values with the `ExtraMode.Type` enum values: an extra-mode value such as `DOUBLE_TEMPO`=20 is not a rhythm-mode value (`RhythmMode.lua:8-34`; `ExtraMode.lua:128-143`).

## Open questions

- No game run was performed; statements are docs-declared or source-reviewed.
- The docs do not state the unit of `startTime` / `duration`; the source usage (`turn.getRawTimestamp()` plus `map.getBeatAt(...)`) was read, but the unit was not proven by a test.
- Which audio/visual systems consume `getTimeAndScale` beyond the trap sprite were not exhaustively traced; the `TimeScale` doc page only lists functions.
- `gameMod.isPermissive()`'s trigger was not read; only the cap difference is recorded.
- `Irregular Rhythm`, `No Beat` and `Double Tempo` player-facing details beyond the wiki's Double Tempo section were not fetched.
- `TempoTrap.lua` were read in the ranges above only; any `sound` or particle hooks outside those lines are not covered.

## Sources read

- Docs: `modules/necro.audio.TimeScale/`; `components/necro.game.data.component.level.TrapComponents/#comp-trapModifyMusicSpeed`; `modules/necro.game.data.modifier.RhythmMode/`.
- Lua: `scripts/necro/audio/TimeScale.lua:26-35,67-80,162-179,199-277`; `scripts/necro/game/trap/TrapTimeScale.lua:11-76`; `scripts/necro/game/data/trap/TempoTrap.lua:7-55`; `scripts/necro/game/data/modifier/RhythmMode.lua:8-72`; `scripts/necro/game/data/modifier/ExtraMode.lua:128-143`; `scripts/necro/client/Room.lua:27-41,54-58`; `scripts/necro/network/Netplay.lua:143`.
- Wiki: `Extra Modes` → `Double Tempo Mode` (wiki-only gameplay framing).
- Related: [Timing](../technical-concepts/timing.md), [Audio](../technical-concepts/audio.md), [Replays](../technical-concepts/replays.md), [Extra modes](../game-mechanics/extra-modes.md), [Item bans](../game-mechanics/item-bans.md), [Topic index](../../topic-index.md).
