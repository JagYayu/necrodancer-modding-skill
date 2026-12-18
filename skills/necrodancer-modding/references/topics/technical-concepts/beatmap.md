---
topic: beatmap
title: Beatmap
group: technical-concepts
coverage: covered
---

# Beatmap

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The per-player beatmap: how to obtain one, beat and time queries, latency/lockout logic and the rhythm properties that change it. Use it for visual/UI cues and as an explanation of timing; it is a client-local clock, never a shared gameplay clock. See [Timing](timing.md), [Input](input.md) and [Synchronization](synchronization.md).

## Verified notes

- **Module surface (`docs: modules/necro.audio.Beatmap/`, `scripts/necro/audio/Beatmap.lua` 715 lines).** Functions: `createStandalone`, `init(playerID)`, `get(playerID)`, `getForEntity(entity)`, `getPrimary`, `getOriginal`, `reset`, `skipOverdueBeats`, `skipOverdueBeatsImmediately`, `getAudioLatency`, `getClockDrift` (source line ranges next). `newBeatmap` is created at line 170.
- **How instances are selected (source-reviewed).** `createStandalone()` (600-602) builds a standalone beatmap with `newBeatmap(true)`. `init(playerID)` (604-606) calls `getOrInit(playerID or 0, false)`; `get(playerID)` (608-610) calls `getOrInit(playerID or 0, true)`—the creation path used by `get` starts suspended. `getForEntity(entity)` (612-618) uses `get(entity.controllable.playerID)` when the argument is a table with `controllable`, else `get()`. `getPrimary()` (620-622) is `getForEntity(focus.getFirst(focus.Flag.BEAT_VISUALS))`. `getOriginal()` (624-639) builds a separate beatmap with `autoPlay=false`, `ignoreRhythm=false`, `skipEveryNth=0`, `subdivision=1`, `suspended=false` and `beatmapOverride=music.getOriginalBeatmap()`. `reset()` (641-646) clears `playerBeatmaps`/`originalBeatmap` and pending skips and copies `clockDrift=music.getClockDrift()`; `skipOverdueBeats`/`skipOverdueBeatsImmediately` at 662-670; `getAudioLatency` 672-674 and `getClockDrift` 676-678.
- **Instance method names (`Beatmap.lua:548-586`).** `getBeatAt`, `getBeatCount`, `getBeatByTime`, `getNearestBeat`, `getMusicBeat`, `getMusicBeatFraction`, `isEndReached`, `isLooping`, `getNextBeatTime`, `getCalibratedMusicTime` (alias of `getMusicTime`), `getVisualMusicTime`, `adjustAutoLatency`, `reduceAutoLatency`, `setAutoLatency`, `getAutoLatency`, `syncCurrentBeatToMusic`, `setRhythmProperties`, `isRhythmIgnored`, `isRhythmAutoPlaying`, `isRhythmSuspended`, `isRhythmEffectivelyIgnored`, `getSubdivision`, `getSkipEveryNth`, `getEarlyThreshold`, `getLateThreshold`, `isBeatTooEarly`, `isBeatTooLate`, `isBeatOverdue`, `isWithinGracePeriod`, `isLockoutActive`, `setCurrentBeat`, `getCurrentBeat`, `inputBeat`, `getBeatInputTime`, `clearBeatInputTimes`.
- **Time math (`Beatmap.lua:211-278`).** `getEffectiveLatency = latency + autoLatency + songOffset` (211-213); `getEffectiveClockDrift = effectiveLatency + clockDrift` (215-217); `getVisualMusicTime = (instantReplay.getTargetTime() or music.getMusicTime()) - effectiveClockDrift` (219-221); `getMusicTime`/`getCalibratedMusicTime = music.getMusicTime() - effectiveLatency` (223-225). `getBeatByTime` (227-235) handles loops; `getNearestBeat` is 237-249; `getMusicBeat(offset) = getBeatByTime(getVisualMusicTime() + (offset or 0)) - 1` (251-253); `getMusicBeatFraction` (255-266) returns 1 when there is no next beat; `getNextBeatTime()` is `getBeatAt(currentBeat + 1)` (268-270); `isEndReached` 272-274 and `isLooping` 276-278.
- **Timing settings (source defaults; users may override).** `latency.audio` user time default 0, range -2.5..2.5 step 0.001 (23-34); auto-calibration factors: hit 0.05 (35-42), miss 0.25 (43-49); cooldown factors 0/0/0.1/0.2 (56-88); `missedBeatToleranceFactor` 0.5 with min 0.05 s and max 0.5 s (89-109); `beatInputTimePersistence` 15 (110-116); `missedBeatGracePeriod` 0.07 (117-123); sync offsets: rhythm toggle 0, autoPlay 0.15, unsuspend 0.3, music change 0.1 (124-151); `clockDriftTolerance` 0.2 (153); `nativeTolerance` is 0.1 on console else 0 (154).
- **Thresholds (`Beatmap.lua:293-343`).** `computeTolerance(beatDiff) = clamp(min, beatDiff * factor, max)`; `getEarlyThreshold` 297-306 and `getLateThreshold` 308-317; `isBeatTooEarly` 319-321 and `isBeatTooLate` 323-325 compare against those; `isLockoutActive` is `inputLockout > 1` (327-329); `isBeatOverdue` 331-343 is false at end, true when autoplay/lockout and `nextBeat < musicTime`, otherwise `not ignoreRhythm and isBeatTooLate`.
- **`inputBeat` state machine (`Beatmap.lua:470-506`).** It clears `graceActive`; returns false at end of the beatmap; when rhythm is effectively ignored or the beat is late it advances `currentBeat`, zeroes `inputLockout` and returns true. When too early it sets `graceActive` from the prior `graceTime`, zeroes grace and (unless auto-playing) raises `inputLockout = min(inputLockout + 1, 4)`, returning false. A valid beat advances `currentBeat`, records `beatInputTimes[currentBeat] = inputTime - clockDrift`, sets grace to `inputTime + missedBeatGracePeriod`, lowers lockout by 2 (floor 0) and returns true.
- **Rhythm properties and auto latency.** `setRhythmProperties` 407-448; `isRhythmEffectivelyIgnored` (399-401) is `ignoreRhythm and not autoPlay`; `isRhythmIgnored` 450-452, `isRhythmAutoPlaying` 454-456, `isRhythmSuspended` 458-460. `adjustAutoLatency` 508-514 lerps toward the hit calibration factor with limit `0.25 / subdivision` and clears `awaitingInput`; `reduceAutoLatency` 516-518; `setAutoLatency`/`getAutoLatency` 520-526; `getBeatInputTime` 528-530; `clearBeatInputTimes` 532-534; `getSubdivision` 536-538; `getSkipEveryNth` 540-542; `isWithinGracePeriod` 544-546. Music events reset state: `event.musicPlay` (680-688) resets on non-crossfade plays and sets `autoLatency=0`; `musicStop` 689-691; unpause 692-694; `gameStateBeginCountdown` clears beat input times (695-699).
- **Do not use it for shared outcomes (`docs: overview/#rhythm`).** Beatmap logic is entirely client-side and not synchronized; each client decides on-time/missed from local timestamps and `necro.audio.Beatmap`. The manual explicitly says beatmap information must not be used for in-turn decisions that affect game state (its example is losing a coin multiplier). The client turns a local input into a directional action or `MISSED_BEAT` (see [Input](input.md)).

## How to do it

1. For HUD beat indicators, use `beatmap.getForEntity(player)` or `beatmap.getPrimary()` inside a render handler, and read `getMusicBeat`/`getMusicBeatFraction` or `getVisualMusicTime`.
2. For an in-turn mechanic, use `ev.turnID` and `turn.getTurnTimestamp(...)`, not a beatmap time. See [Timing](timing.md).
3. If you need thresholds, call the object's getters (`isBeatTooEarly`, `isBeatTooLate`, `isLockoutActive`) instead of duplicating the formulas; the defaults are settings-driven.
4. Do not cache a beatmap object across player resets or level loads; re-acquire it after `reset`/events. Guard the nil returned by `getPrimary`/`getForEntity`.
5. Use `getAudioLatency`/`getClockDrift` for measurement and display; leave `setAutoLatency` and rhythm properties alone unless you are implementing rhythm behaviour.

## Minimal example

```lua
local beatmap = require("necro.audio.Beatmap")

local bm = beatmap.getPrimary()   -- beatmap of the focus BEAT_VISUALS entity
if bm then
    local beat = bm.getMusicBeat(0)
    local fraction = bm.getMusicBeatFraction()
    -- draw these in a render handler only
end
```

The getters and return conventions follow `Beatmap.lua:251-266,620-622`; this was not shown in a live game in this pass.

## Pitfalls and review checks

- Beatmap timing depends on client calibration, latency and (in replay) the instant-replay clock; two clients may legitimately disagree.
- A beatmap query inside `event.turn` that decides damage, drops or score is a desync risk; the manual says the data is client-local.
- `getVisualMusicTime` is the display clock (it subtracts effective latency plus clock drift and honours the replay target time); do not use it for logic.
- `getMusicBeat` subtracts one from `getBeatByTime`; do not “correct” the value without reading 251-253.
- After a reset or when a player is gone, `getForEntity`/`getPrimary` may be nil; always guard.
- Default thresholds above are user settings; never hard-code 0.05/0.5/0.07 seconds as constants in gameplay code.

## Open questions

- Some setter contracts (for example `setRhythmProperties` field shapes) were not fully read; use the field page and source 407-448 before calling them.
- No rhythm-character timing was exercised in a live test during this pass.

## Official-mod examples (v0.14.0 — static source review only)

- **RC's hand-drawn beat chart** (`RCText.lua` special `beatmapNum`) calls `bm.getBeatAt`, `bm.getVisualMusicTime() + render.getVideoLatency()`, and `bm.getMusicBeat()`; it labels Early/Late and Pre/Post. Its `special.beatmap` reuses the engine's `BeatBarHUD.render` (`:206-208,224-371`). [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.audio.Beatmap/`, `overview/#rhythm`, `#determinism`.
- Lua: `scripts/necro/audio/Beatmap.lua:23-154,170,211-278,293-343,399-460,470-546,548-586,600-699`.

Related: [Timing](timing.md) · [Input](input.md) · [Synchronization](synchronization.md) · [Topic index](../../topic-index.md)
