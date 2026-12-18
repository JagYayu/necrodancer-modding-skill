---
topic: timing
title: Timing
group: technical-concepts
coverage: covered
---

# Timing

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The simulation turn clock (30 turns/second), the difference between scaled and raw timestamps, deterministic one-shot scheduling with `necro.game.system.Delay`, real-time `system.utils.Timer` objects, and tempo regions in `necro.audio.TimeScale`. Read this before writing "run this effect after N seconds" logic.

## Verified notes

### The turn clock (`necro.cycles.Turn`)

- `currentTurnID = snapshot.variable(0)` and `turnsPerSecond = 30` (scripts/necro/cycles/Turn.lua:118-119). `turn.Progress` is `PLAYER_ACTIONS=1`, `ENEMY_ACTIONS=3` (L111-114).
- `getTurnIDForTime(seconds) = floor(seconds * 30)`; `getTurnTimestamp(turnID) = turnID / 30`; `getRawTimestamp(turnID) = timeScale.getRawTimeForScaledTime((turnID or currentTurnID)/30)` (Turn.lua:153-163). The manual describes `getTurnTimestamp` as the scaled time that accounts for tempo changes, and `getRawTimestamp` as the raw real-life time that ignores them (docs: `modules/necro.cycles.Turn/`).
- `getTargetTurnID()` is `max(getTurnIDForTime(music.getMusicTime()), clientActionBuffer.getTargetTurnID())` — the turn at which new actions should be inserted per the manual (Turn.lua:123-125). `getSimulationTargetTurnID()` is the turn up to which state should be simulated; it branches for sequence sync/fast-forward (`skipModeActive` → `0`, else `getLatestTurnID()`), active instant replay (`instantReplay.getTargetTurnID()`), a replay (`min(replayResources.getTurnIDLimit(), target)` or target), else the normal target (L127-143).
- `getCurrentTurnID()` returns `activeTurnID or currentTurnID`; `getActiveTurnID()` returns `activeTurnID` (L145-151). `isLatestTurnReached()` is `currentTurnID > clientActionBuffer.getLatestTurnID()` (L165-167). `turn.process(target, limit)` loops `clientActionBuffer.getTurnsInRange(currentTurnID, target, limit)`, sets `activeTurnID = turnData.turnID`, zeroes `progress`, and fires the ordered `event.turn` selector; it returns true if it processed a turn (L169-184).
- Event wiring: `event.tick` calls `turn.process()` when in game (L194-198); `gameStateLevel` resets `currentTurnID = 0` (L199-201); `event.turn` handler `updateCurrentTurnID` sets `currentTurnID = activeTurnID + 1` and `progress = 0` (L202-205). The turn selector order (L18-109) places `pendingDelays` after `pendingTraps`, before `resetAnimations` and the action/AI stages. Do not call `turn.process` just to "fast forward": it is the simulation driver.

### `Delay` — turn-safe one-shot scheduling (`necro.game.system.Delay`)

- `Delay.register(name, func, flags)` must be called at load time. It prefixes `name` with the mod namespace, merges the default flag `immediate = true`, registers the callback through `event.delayExpired`, and returns an invocation function with the order `(entity, delayTime, parameter)` (scripts/necro/game/system/Delay.lua:140-163). `func` receives `(entity, parameter)` (L140-150; docs: `modules/necro.game.system.Delay/`).
- `Delay.new(func, flags)` also must be called at load time and returns a callable table. Its call order is different: `(entity, parameter, delayTime)` with defaults `delayTime or 0` (Delay.lua:165-190,179-181). This order mismatch with `register` is a classic bug.
- Flags (docs `Delay.Flags`): `processOnPlayerAction` (run earlier when the affected player acts), `processOnLevelComplete` (run earlier when the level ends), `timeout` (number; force the host to create an action if a remote client is unresponsive), `lazy` (may run later if no turns occur; does not create a DELAY turn), `immediate` (0-duration delays execute instantly instead of on the next frame; default for `register`), `unique` (at most one pending instance of that delay name per entity) (docs; usage at Delay.lua:75-85,251-261).
- The callback is associated with an entity. `registerImpl` looks up `ecs.getEntityByID(ev.entityID)` and skips the callback if the entity is gone (L140-150). `Delay.cancel(entity, name)` removes pending entries for that entity id and name; `Delay.reschedule(entity, name, delayTime)` updates their target time (L192-204). `unique` compares pending entries by `name` + `entityID` (L75-81).
- Internals make it deterministic: pending delays live in `pendingDelays = snapshot.levelVariable({}, true)` (L30); `setTargetTime` computes `getTurnTimestamp(currentTurnID) + clientActionBuffer.getTimeDifference(playerID, currentTurnID) + delayTime` (L52-62); `insertDelayActionIfNeeded` picks `turnID = getTurnIDForTime(targetTime)`, clamps it to the player's next beat if the beatmap is active (not suspended/ignored/ended), enforces `latestTurnID + 1`, and adds an `action.System.DELAY` action with a millisecond offset (L96-116).
- The `event.turn` handler `processPendingDelays` computes the maximum DELAY/action time seen in the turn, marks players whose action has `ability.Flag.PREEMPT_DELAYS`, and fires `event.delayExpired` for entries whose `targetTime` is reached (L263-288,251-261). `event.frame` runs `processImmediateDelays` for `immediate` entries (L228-243,289); `event.levelComplete` flushes `processOnLevelComplete` entries (L290-294). A client tick loop watches music time and inserts the DELAY action when due (L118-138); `timeout` lets the host insert it for an unresponsive remote player (L131-135).
- `Delay.processPreemptively(condition)` and `Delay.processImmediateDelays()` exist, but the manual calls preemption "usually not necessary or recommended" (docs).

### Real-time helpers and tempo (`Timer`, `TimeScale`)

- `system.utils.Timer.new()` creates a stopwatch backed by `bridge.util.getGlobalTime` with only `getTime` and `reset`; `newPausable()` adds `pause`/`unpause`/`setTime`/`addTime`; `newScalable()` adds `setScale`/`getScale` (scripts/system/utils/Timer.lua:7-133). `timer.getGlobalTime()`, `timer.seconds`, `timer.milliseconds` (`*0.001`), `timer.microseconds` (`*1e-6`), `toSeconds`/`toMilliseconds`/`toMicroseconds`, `unixTimestamp`, and `dateTime` with a whitelist of formats are exposed (L135-191). These are wall-clock helpers and are not part of the deterministic turn simulation.
- `necro.audio.TimeScale` stores `nextRegionID`, `scaleRegions`, `scalePoints` as `snapshot.levelVariable` state (scripts/necro/audio/TimeScale.lua:26-30). Scale is bounded: minimum 0.125, maximum 4 (8 when `gameMod.isPermissive()`) (L32-35). `getTimeAndScale(rawTime)` returns `(scaledTime, scale)`; `getRawTimeForScaledTime(scaledTime)` inverts it (L162-179).
- `TimeScale.addRegion(startTime, duration, scale, fadeInTime, fadeOutTime)` returns a region id; it clamps `startTime >= 0`, fades to at least `2e-6`, and a non-nil duration to at least fadeIn+fadeOut+that (L199-218). `addInfiniteRegion(startTime, scale, fadeInTime)` passes `duration = nil` (L220-222). See also `removeRegion`, `makeRegionInfinite`, `isValidRegion`, `getRegionIDs`, `getRegion`, `getScalePoints`, `reset` (L224-277).
- Real usage: `TrapTimeScale.lua` takes `startTime = turn.getRawTimestamp()` and `duration = map.getBeatAt(...)`, calls `timeScale.addRegion(startTime, duration, attr.factor, attr.fadeIn, attr.fadeOut)`, and on death calls `timeScale.makeRegionInfinite(region)` (scripts/necro/game/trap/TrapTimeScale.lua:61-75). Region start/duration are therefore in raw-time units.
- The manual's TimeScale functions have no prose (docs: `modules/necro.audio.TimeScale/`); the signatures and behavior above are source-reviewed.

## How to do it

1. For a gameplay effect after a delay, register once at load time: `local run = Delay.new(fn, flags)` then call `run(entity, parameter, delayTime)` from a turn-safe handler. Use `Delay.register` only if you need a stable name for cancel/reschedule (`Delay.cancel(entity, name)`); its returned function takes `(entity, delayTime, parameter)` (Delay.lua:152-163).
2. For an absolute deadline, compare turn IDs: `local target = turn.getTurnIDForTime(nowSeconds + 2.0)`, then compare against `turn.getCurrentTurnID()` or store it. Use `turn.getTurnTimestamp(target)` only when you need the scaled display time. Do not add raw-time seconds to a turn timestamp.
3. Use `TimeScale.addRegion(turn.getRawTimestamp(), duration, ...)` for a temporary global tempo change. Keep the returned region id, remove it or call `makeRegionInfinite` on death, and remember the 0.125–4 (permissive 8) limits (TimeScale.lua:32-35,199-253).
4. Use `Timer` / `music.getMusicTime()` only for presentation or UI time; never use them to decide damage, movement or drops (the deterministic state lives in `snapshot` variables and turn actions).

## Minimal example

```lua
local Delay = require "necro.game.system.Delay"

-- top level (load time): returns a callable (entity, parameter, delayTime)
local burnOut = Delay.new(function(entity, parameter)
  -- callback runs in the delayExpired turn context, while entity still exists
  if entity and parameter == "burn" then
    -- apply the gameplay effect with the normal turn-safe APIs here
  end
end, { processOnPlayerAction = true })

-- call from a turn-safe handler; note the argument order differs from register():
-- burnOut(entity, "burn", 0.5)
```

Static sketch only (not executed in-game for this pass): the names and argument order are from Delay.lua:152-190 and the docs page. The callback body is intentionally left to the real effect; no damage module is invented here.

## Pitfalls and review checks

- **Argument order**: `Delay.register` returns `fun(entity, delayTime, parameter)`; `Delay.new` returns `fun(entity, parameter, delayTime)` (Delay.lua:152-190). Passing a number as the second argument to a `Delay.new` callable makes it the parameter and the delay silently defaults to 0.
- Both `Delay.register` and `Delay.new` document "must be called at load time" (docs: `modules/necro.game.system.Delay/`). Do not create delay handlers inside a loop or per-turn handler.
- Entity despawn cancels the callback (docs; Delay.lua:140-150). Do not hold a stale entity wrapper and assume the callback fires.
- A DELAY action clamps to the next beat for players with an active beatmap and to `latestTurnID+1` (Delay.lua:104-115). The effect is therefore not exactly at the requested wall time; plan around turn/beat granularity, not real seconds.
- `processOnPlayerAction` uses the player's preempting action flags; `unique` only compares pending entries of the same delay name and entity (Delay.lua:75-81,251-261).
- `TimeScale` regions and `Delay` pending lists are `snapshot.levelVariable` state (TimeScale.lua:26-30; Delay.lua:30): they roll back with the level. Round-tripping or snapshot-loading is not a safe place to recreate your own timers.
- `Timer` is global wall-clock time (Timer.lua:3-5,135-137); using it to write ECS during a tick can break determinism — use it only for non-gameplay presentation.
- `getTurnTimestamp` is scaled and changes with tempo; `getRawTimestamp` is unscaled. Use raw time for TimeScale region boundaries and scaled timestamps for turn-based arithmetic (Turn.lua:153-163).
- Don't call `turn.process(...)` or `turn.increaseProgress()` from mod code to advance the game; `process` is the simulation driver (Turn.lua:169-205).

## Open questions

- Delay's `event.delayExpired` ordering relative to other code in the same turn (and whether mods can reliably add handlers to it) was not tested; the manual documents only the main flags.
- The exact rule for the `skipModeActive → 0` branch in `Turn.getSimulationTargetTurnID` is not explained in the source or docs (Turn.lua:127-133).
- No live timing test was run for this pass; all scheduling claims are from source and manual text. The `Timer.newPausable().isPaused()` return (`startTime ~= nil`) looks inverted at Timer.lua:59-61 and should be verified before relying on it.

## Official-mod examples (v0.14.0 — static source review only)

- **Fixed substeps from engine ticks (Drift).** `event.tick` order `input`, seq −1 reads `ev.deltaTicks` + `Tick.getFloatDeltaTicks()` and runs `tickCarPhysics` once per whole tick; the fractional remainder goes to collision. Tick global order is input before turn (`Tick.lua:59-71`). [Drift study](../../official-mod-studies/drift.md)
- **Scalable presentation timer (RC).** `timer.newScalable()` with a snapshot `timerScale`; setting the scale also writes `netplay.RoomAttribute.TEMPO_MULTIPLIER` and only happens at `event.updateVisuals` order `clearCaches`. [RC study](../../official-mod-studies/rc.md)
- **Step timing rules (RC).** `rcStep.times[i]` is a number (global timer), `false` (wait for `beatmap.getPrimary().getMusicBeat()` change), or `nil` (manual). [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.cycles.Turn/`, `modules/necro.game.system.Delay/` (Delay.Flags + function docs), `modules/necro.audio.TimeScale/`, `modules/system.utils.Timer/`.
- Lua: `scripts/necro/cycles/Turn.lua` (1-110, 111-205); `scripts/necro/game/system/Delay.lua` (whole file); `scripts/system/utils/Timer.lua` (whole file); `scripts/necro/audio/TimeScale.lua` (1-60, 160-279); `scripts/necro/game/trap/TrapTimeScale.lua` (61-75).
- No game log/observation for this pass.

Related: [Beatmap](beatmap.md) · [Audio](audio.md) · [Synchronization](synchronization.md) · [Topic index](../../topic-index.md)
