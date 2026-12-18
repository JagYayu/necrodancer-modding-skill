---
topic: instant-replays
title: Instant replays
group: technical-concepts
coverage: covered
---

# Instant replays

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The short client-side "post-death replay" that loops the last seconds of gameplay behind/around the run-summary screen. It is a presentation replay built from local turn state; it is not the persisted `.necroplay` system covered by [Replays](replays.md). The whole implementation is `necro.client.replay.InstantReplay` (scripts/necro/client/replay/InstantReplay.lua), driven from `RunSummary`.

## Verified notes

### Settings and the perspective enum

- `instantReplayEnabled` is `settings.overridable.bool`, default `true`, id `replay.instant.enabled`, name `Enable post-death replay` (InstantReplay.lua:29-34). `instantReplayDuration` is `settings.user.time`, default 10, minimum 1, maximum 30, id `replay.instant.duration`, ADVANCED (L35-43). `instantReplayPerspective` is `settings.overridable.enum`, default `ALTERNATING`, id `replay.instant.perspective`, ADVANCED (L68-75). `replay.instant.allowSkip` is a `settings.user.bool` default true named `Skip post-death replay`; its key is `controls.Misc.PAUSE` (scripts/necro/client/RunSummary.lua:66-75,279-281).
- `InstantReplay.Perspective` is a sequence: `PLAYER=1` with `active=false`; `ALTERNATING=2` with `active = function() return loopParity end`; `ENEMY=3` with `active=true` (InstantReplay.lua:52-67). The enum descriptions say PLAYER follows the player view, ALTERNATING alternates player/killer, and ENEMY follows the killer when an enemy did it (L54-65).

### Starting and the target clock

- There is no self-triggering event subscription. `RunSummary.showPostGameScreen(summary)` starts the replay after `runSummary.dismiss(summary)` succeeds: if `instantReplay.isSettingEnabled()` and there is no `replayPlayer.getAutoSkipTargetLevel()`, it calls `instantReplay.start(nil, summary.instantReplayTurnID or summary.turnID, not localCoop.isLocal(summary.playerID) and summary.playerID or nil, summary.instantReplayPerspective)` (RunSummary.lua:234-249).
- On death, `RunSummary` records `instantReplayTurnID = turn.getCurrentTurnID() + turn.getTurnIDForTime(1.5)` and `instantReplayPerspective = ev.killer and ev.killer.id` in the death summary (RunSummary.lua:374-399). The victory summary (`autoDismiss=true, victory=true`) has no killer fields (L429-441). The start call is in the shared summary screen, so the code path is not restricted to death despite the setting name.
- `start(firstTurnID, lastTurnID, playerID, perspectiveTargetID)` sets `targetPlayerID` and `perspectiveOverride`; `timestampEnd = turn.getRawTimestamp(lastTurnID or turn.getCurrentTurnID())`; `timestampBegin = max(0, firstTurnID and turn.getRawTimestamp(firstTurnID) or timestampEnd - instantReplayDuration)`; creates `loopTimer = timer.newScalable()` and `loopParity = false`; calls `sound.startSuppression(sound.Suppression.INSTANT_REPLAY)` then `seekToTargetTime()` (InstantReplay.lua:87-97).
- `getTargetTime()` returns `timeScale.getTimeAndScale(timestampBegin + loopTimer.getTime())` — the first return value is scaled time; `getTargetTurnID()` is `time and turn.getTurnIDForTime(time)` (InstantReplay.lua:130-140). `seekToTargetTime()` performs `replaySeek.perform(getTargetTurnID())`, then camera snap, `focus.update()`, `perspective.update()`, `vision.rebuildPerspectiveRevealedTiles()`, `vision.updateInstantly()`, `visualUpdate.trigger()` (L77-85).
- The tick handler reads the current scale from `getTargetTime()` and applies it to `loopTimer.setScale(scale)`. When `timestampBegin + loopTimer.getTime() >= timestampEnd`, it resets the loop timer, flips `loopParity`, and seeks to the target again (InstantReplay.lua:176-192). The loop is therefore driven by the raw timestamp range and the current TimeScale.

### Perspective, focus and vision

- `getTargetEntity()` returns `perspectiveOverride` only when `Perspective.data[current].active` is true and the entity is still focusable; otherwise it returns `player.getPlayerEntity(targetPlayerID)` (InstantReplay.lua:223-235). Because ALTERNATING's `active` reads `loopParity`, the view switches between the player and the killer each loop.
- While active, `event.updateFocusedEntities` sets the target's `focusable.flags = focus.Type.SPECTATE_SINGLE` and replaces `ev.entities` with that single entity (L237-248). `event.objectUpdatePerspective` (filter `!visionRaycast`, order `instantReplay`) sets `ev.perspective[TILE_REVEAL_ALL] = true` (L249-256). `event.visibility` clears silhouette and marks `visibleByTelepathy` entities visible (L257-274).

### Stopping and interruption

- `stop(skipSimulation)` clears timestamps, `loopTimer`, parity and target IDs. If `skipSimulation` is false it runs `turn.process()`, `animationTimer.reset()`, `beatmap.skipOverdueBeats()` and `visualUpdate.triggerImmediately()`; then it always calls `musicContinuity.reset()` and `sound.stopSuppression(INSTANT_REPLAY)` (InstantReplay.lua:99-118). `isActive()` is simply `loopTimer ~= nil` (L124-126).
- Built-in lifecycle: `gameStateReset` calls `stop(false)`; `gameStateLevel` calls `stop(true)` and clears the skip-message markers (L193-201). `resumeAfterInterruption()`: if a level transition is pending → `stop()`; otherwise → `seekToTargetTime()` (L166-174).
- `event.clientMessage` for `LEVEL_COMPLETION_HINT` (deduped by `message.turnID`) runs `turn.process(clientActionBuffer.getLatestTurnID())`, `runSummary.checkFinalization()`, then `instantReplay.resumeAfterInterruption()` (L202-210). `event.levelComplete` (handler `notifyHost`) sends the reliable `Netplay.MessageType.LEVEL_COMPLETION_HINT`, `{turnID = turn.getCurrentTurnID()}`, to the game channel for non-host clients when the completion is networkable, has a target level, and was not sent for this turn (L211-221).
- `RunSummary.updateRunSummary` calls `instantReplay.resumeAfterInterruption()` again after the final sequence-sync completes (RunSummary.lua:333-365); `runSummary.isReadyToFinalize()` excludes a pending instant replay (L199-201).

### Other systems that test the active state

- `Turn.getSimulationTargetTurnID()` returns `instantReplay.getTargetTurnID()` while a replay is active (scripts/necro/cycles/Turn.lua:134-135) — the replay is simulated through the ordinary turn pipeline, which is why `stop(true)` can skip work.
- `Input.isBlocked()` includes `instantReplay.isActive()` (scripts/necro/client/Input.lua:263); `LevelTransition` treats it specially (scripts/necro/client/LevelTransition.lua:29); `Music` and `MusicLayers` branch on it (scripts/necro/audio/Music.lua:211; scripts/necro/audio/MusicLayers.lua:88). `AnimationTimer.isReplaying()` is `replayPlayer.isActive() or instantReplay.isActive()` (scripts/necro/render/AnimationTimer.lua:39-41).

## How to do it

1. Do not call `instantReplay.start(...)` from a mod; let the built-in `RunSummary` flow start it after the player dismisses the summary. Respect `isSettingEnabled()` (InstantReplay.lua:29-34,158-164).
2. For a read-only HUD or cutscene alignment, query `isActive()`, `getTargetTurnID()` and `getTargetTime()` inside a tick/render handler. Use the turn ID if you are comparing with turns; the time is scaled presentation time (InstantReplay.lua:130-140).
3. Change the perspective only through `setTargetPlayerID(playerID)` / `setPerspectiveOverrideEntityID(entityID)` while `isActive()` and after reading `getPerspectiveSetting()` (L142-164). The override is ignored for `PLAYER` perspective (L223-225).
4. To suppress your own audio/visual effects during the replay, check `InstantReplay.isActive()` first. If you must stop it, pass `skipSimulation` deliberately: `true` skips the queued simulation, `false` runs `turn.process()` before clearing (L99-118).
5. If a level transition interrupts you, mirror the built-in `resumeAfterInterruption()` rule rather than re-starting a new replay (L166-174).

## Minimal example

```lua
local InstantReplay = require "necro.client.replay.InstantReplay"

-- read-only observation; static sketch (not executed in-game for this pass)
event.tick.add("MyMod_watchInstantReplay", "instantReplay", function()
  if InstantReplay.isActive() then
    local targetTurn = InstantReplay.getTargetTurnID()
    local targetTime = InstantReplay.getTargetTime() -- scaled seconds
    -- draw only; do not feed these into gameplay decisions
  end
end)
```

This uses only documented getters (`isActive`, `getTargetTurnID`, `getTargetTime`) and adds no gameplay state. The tick handler is illustrative; its presence does not start a replay.

## Pitfalls and review checks

- This is not the saved-replay system. There is no `ReplayRecorder` input log here: the view is generated by seeking the current simulation/rollback state through `replaySeek.perform` (InstantReplay.lua:77-85; scripts/necro/client/replay/ReplaySeek.lua:31-42).
- `stop(true)` skips simulation work; calling it speculatively during a live run can drop the expected state progression. Built-ins use it only on `gameStateLevel` (L196-201).
- Time is raw-timestamp based: `timestampBegin`/`timestampEnd` come from `turn.getRawTimestamp`, while `getTargetTime` converts through `TimeScale.getTimeAndScale` (L87-97,130-140). It is presentation clock, not a substitute for `turn.getTurnTimestamp` in gameplay.
- The loop never stops by itself; only `stop`, a gameState reset/level change or an interrupting flow ends it (L99-118,193-201).
- `instantReplayEnabled` and `instantReplayPerspective` are `overridable` settings; fetch them with the getters rather than caching them at load time (L29-34,68-75,158-164).
- `RunSummary` only starts a replay when `replayPlayer.getAutoSkipTargetLevel()` is nil (RunSummary.lua:240-242), so don't expect it while a replay is being auto-skipped.
- The `ALTERNATING` view is a function of `loopParity`, which changes only at the end of each loop tick (L59-61,184-190). Code that reads the perspective target must re-evaluate it every frame.
- No API was found for adding your own segment; adding one would mean calling internal start/stop and is source-unverified in an actual game (see Open questions).

## Open questions

- No instant replay was triggered or verified in the live game in this pass; the exact visible timing and how the summary screen dismisses after it were not observed.
- How the skip key (`replay.instant.allowSkip`) stops the replay at runtime was not traced end-to-end: `RunSummary` reads the key, but no direct `instantReplay.stop` call from that path was found in the files read.
- `event.clientMessage` field shape for `LEVEL_COMPLETION_HINT` comes from the handler body (uses `message.turnID`) and is not in the manual entries reviewed.
- Whether a mod can add a custom instant-replay segment is not documented; the module's start accepts only turn/time bounds.

## Sources read

- Manual: `modules/necro.client.replay.InstantReplay/` (Perspective enum and all listed functions).
- Lua: `scripts/necro/client/replay/InstantReplay.lua` (whole file: 29-43, 52-75, 77-164, 166-221, 223-276); `scripts/necro/client/RunSummary.lua` (66-75, 199-249, 279-281, 333-365, 374-441); `scripts/necro/cycles/Turn.lua` (123-143); `scripts/necro/client/Input.lua` (263); `scripts/necro/client/LevelTransition.lua` (29); `scripts/necro/audio/Music.lua` (211); `scripts/necro/audio/MusicLayers.lua` (88); `scripts/necro/render/AnimationTimer.lua` (39-41).
- No game log/observation for this pass.

Related: [Replays](replays.md) · [Run summary](run-summary.md) · [Timing](timing.md) · [Topic index](../../topic-index.md)
