---
topic: level-completion
title: Level completion
group: game-mechanics
coverage: covered
---
# Level completion

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How a level ends: the `descent` component and its `Descent.Type` variants, how a player's descent state becomes a completed exit, exit-requirement counting and thresholds, the pending-completion gate, and the `event.levelComplete` ordered notification that transitions to the next level or the run summary. Related: [Level generation](../game-mechanics/level-generation.md), [Segments](../game-mechanics/segments.md), [Spectating](../game-mechanics/spectating.md), [Run summary](../technical-concepts/run-summary.md), [Timing](../technical-concepts/timing.md).

## Verified notes

- **Descent types (docs + source).** `Descent.Type` is `NONE`=0, `STAIRS`=1, `TRAPDOOR`=2, `RHYTHM`=3 and `CRACKED_FLOOR`=4 (the docs module also lists `CryptArena_PVP_VICTORY`=5) (`scripts/necro/game/character/Descent.lua:56-73`; docs: `modules/necro.game.character.Descent/`). `STAIRS` sets `allowAscent`, `collectCurrency`, `damageImmunity`, `grooveChainImmunity` and `silent`. The source's `trapdoorEntry` table (`39-54`) also carries `animation`, `disableInteractions`, `modifyAttackableFlags`, `modifyCollisionMask`, a duration of `timer.seconds(2)`, `ambush`, `dropGrooveChain`, `overlay` (fade out 2 s), `musicFadeDelay` 1750 ms and `musicFadeDuration` 250 ms; `TRAPDOOR` = `trapdoorEntry(true, true)`, `RHYTHM` = `trapdoorEntry(false, false)` and `CRACKED_FLOOR` = `trapdoorEntry(true, false)` (`70-72`).
- **Threshold settings (source).** Four source settings feed the decision: `exitRequirementPercentage` (UI name “Players required”; default is 1 when Synchrony is loaded, else 0), `exitRequirementMinimum` (default 1), `exitRequirementMaximum` (default 8), plus `defaultDuration` 0.4 and `levelTransitionDelay` 0.2 (`Descent.lua:85-123`). The setting IDs were not captured. `isRequirementMet(total, matching)` is `matching >= clamp(exitRequirementMinimum, exitRequirementPercentage * total, exitRequirementMaximum)` (`204-206`).
- **Counting exits (source).** `countExitEntities(countActive)` scans entities that have both `descent` and `descentExitLevel`, skips dead ones, and classifies each as matching if `descent.complete` (or, when `countActive` is true, `descent.active`); otherwise it is pending unless `spectator.active` is true. It returns `total, matching` (`Descent.lua:145-162`). A non-active descending player therefore counts toward `total` but not `matching`; a spectator counts toward neither. `isExitRequirementVisuallyMet()` uses the active count; `isExitRequirementLogicallyMet()` uses `complete` only (`208-214`).
- **Starting a descent (source).** `Descent.perform(entity, descentType)` requires an entity with a `descent` component and no already-active descent. It deep-copies the type table, fires the `descentCheck` object event with the parameters, returns false when a handler set `suppressed`, then fires `descentBegin` with `type` and the other parameters and returns true (`Descent.lua:164-182`). The built-in `descentBegin` handlers set `descent.active = true` and the `type` (`263-269`), compute `exitRequirementMet = isExitRequirementVisuallyMet() and currentLevel.getMode().levelTransitionsEnabled ~= false` and, when met, set `allowAscent=false` (STAIRS also gets animation and a collision-mask change) (`270-281`), and apply the remaining duration, immunity, targeting, sound, overlay and animation fields (`283 onward`). `descent.ascend` is the ascent counterpart (`184-194`); `descent.drop` is deprecated in favour of `Descent.perform(entity, Descent.Type.TRAPDOOR)` (`196-198`). `event.objectDescentBegin` documents the parameter fields `type`, `duration`, `damageImmunity`, `grooveChainImmunity`, `modifyAttackableFlags`, `modifyCollisionMask`, `disableInteractions`, `ambush`, `overlay`, `animation`, `musicFadeDelay`, `musicFadeDuration` and `silent`, in its handler order (docs: `events/object/#event-objectDescentBegin`).
- **Who calls it (source).** `Descent.perform` is called from `scripts/necro/game/tile/LevelExit.lua:117,122` (stairs/tile exits), `scripts/necro/game/spell/Spell.lua:795` (using `spellcastDescent.type`), `scripts/necro/game/object/Shrine.lua:397` (`Descent.Type.RHYTHM`), `scripts/necro/game/trap/TrapInfliction.lua:37` (using `trap.trapDescend.type`), and `NeeroDancer1.lua` (boss). The shared shape is a caller-supplied descent type table plus an entity that already has `descent`.
- **Completing and the pending gate (source).** `Descent.completeLevel(entity)` sets the module-level `levelCompletionPending` to true only when it is still `nil` (`Descent.lua:216-220`); it is a per-level snapshot variable (`124`). `exitIfRequirementIsMet` calls it when the logical requirement is met (`222-226`). `performAutomaticLevelCompletion` handles exits that complete without a player's descent action: if the logical requirement holds and `automaticLevelCompletionPending` is not set, it marks the pending flag, starts the fade and enqueues completion after `levelTransitionDelay` (`254-261`). `event.turn`'s `completeLevel` handler then fires the `levelComplete` selector only if a level is pending and `currentLevel.getMode().levelTransitionsEnabled ~= false`: the payload has `targetLevel = (not currentLevel.isFinal()) and currentLevel.getNumber() + 1 or nil` and `networkable = not replayPlayer.isActive()`; it returns early otherwise (`623-644`). `CurrentLevel.isFinal()` is documented as the last level in the run sequence; some modes (all-characters) override what that means (docs: `modules/necro.game.level.CurrentLevel/#func-isFinal`).
- **The completion notification (docs).** `events/level/#event-levelComplete` lists the handlers in order: `collectItems`, `dad`, `pendingDelays`, `speedrunTimer`, `unlocks`, `ensemble`, `multiChar`, `stats`, `deathless`, `resetPlayers`, `cutscene`, `winScreen`, `nextLevel`, `notifyHost`. Source-side listeners include `scripts/necro/client/LevelTransition.lua:47` (`switchToNextLevel`), `scripts/necro/client/RunSummary.lua:429` (`handleRunSummary`), `SpeedrunTimer.lua:106`, `InstantReplay.lua:211`, `ExtraMode.lua:428` (`unlockExtraModes`), `Progression.lua:404` (`unlockPlayableCharacters`), `Delay.lua:290` and `Player.lua:517` (`resetPlayers`). The selector receives `targetLevel` and `networkable` as above; `isFinal` produces a nil target and lets the run-summary path run instead.
- **Related components.** The docs expose `descentAllowAscent` (used by `Spectator` to let a non-spectating player ascend from a descent tile: `scripts/necro/game/character/Spectator.lua:105-109,140-142`), `descentSpectateOnCompletion` (spectator enabling on descent end; `Spectator.lua:466-477`) and `descentExitLevel` (the counting pair above). `Spectator.lua` also provides the reminder that a completion-time spectator is not a participant in the exit count.

## How to do it

1. Give the exit entity a `descent` component, then call `Descent.perform(entity, Descent.Type.TRAPDOOR)` (or your own type table). The engine handlers will fill `descent.active`, `descent.type` and the movement/attackability side effects. If you need to veto or customise the start, use the `descentCheck` object event and set `parameters.suppressed = true` (source `Descent.lua:164-182`); after the built-in `descentBegin` handlers have run, the state is authoritative.
2. To change how many players must exit, change the exit requirement settings (UI “Players required”, lines 85-107) or use a mode's `levelTransitionsEnabled` gate (`Descent.lua:270-281,634-643`). The requirement is a clamp, not a simple percentage: `matching >= clamp(min, percentage * total, max)` with defaults 1/1/8.
3. Observe the ordered completion pipeline with `event.levelComplete.add("myModOnComplete", "stats", function(ev) ... end)` (the order slot is positional in the docs order list; `stats` sits after `ensemble`/`multiChar` and before `deathless`). At that point `ev.targetLevel` is the next level number, or nil for the final level. Do not call `levelComplete` to start a transition yourself: it is the notification dispatched by the `event.turn` handler after `levelCompletionPending` is set (`Descent.lua:623-644`).
4. To complete a level from a custom effect, call `Descent.completeLevel(entity)` (after the entity has finished its descent) rather than writing `levelCompletionPending`. Use `performAutomaticLevelCompletion` for the fade-plus-delay path (`216-220,254-261`).
5. Test in a transition-enabled mode. If `levelTransitionsEnabled` is false, the descent's `exitRequirementMet` is false and the turn handler never fires (`270-281,634-643`). Remember `countExitEntities` ignores spectators in both counts (`145-162`).

## Minimal example

```lua
local Descent = require "necro.game.character.Descent"

-- Source-inferred (not run in-game): the entity must already have a descent component.
Descent.perform(entity, Descent.Type.CRACKED_FLOOR)

-- Observe the ordered completion pipeline before the next-level handler runs.
event.levelComplete.add("myModOnLevelComplete", "stats", function(ev)
    -- ev.targetLevel is the next level number, or nil when currentLevel.isFinal()
end)
```

## Pitfalls and review checks

- `levelCompletionPending` is a one-way latch for the level: `completeLevel` only sets it when it is `nil` (`Descent.lua:216-220`). A second exit or a direct `completeLevel` call does not queue a second completion. Do not use it as a per-entity flag.
- `Descent.perform` returns false for an already-active descent and for a `suppressed` `descentCheck` result (`164-182`). Check the return before assuming `descent.active`.
- `isExitRequirementVisuallyMet` (active descents) and `isExitRequirementLogicallyMet` (completed descents) differ by one step (`208-214`); a HUD built on the wrong one can say “ready” before the level actually completes.
- Spectators are excluded from both `total` and `matching` (`145-162`), while dead entities are skipped too. Adding a new non-player entity with `descent` and `descentExitLevel` can change the requirement arithmetic without being a player.
- `targetLevel` is nil when `currentLevel.isFinal()` and `networkable` is false during instant replay (`634-643`). A handler that assumes a number or a network broadcast will break in those cases.
- The Level Completion event handlers run in a fixed order. Registering with the same order can interleave unpredictably; choose an order slot whose neighbours make sense for your read (for example `stats` for read-only accounting, before `resetPlayers`).
- `exitRequirementPercentage` defaults to 1 with Synchrony and 0 without it (`85-93`), and the clamp's maximum is 8. Do not hard-code “all players must exit” without reading the setting; the requirement can be lower than the player count.
- `Descent.drop` is deprecated (`196-198`). Do not add new calls to it.

## Open questions

- No game run was performed; statements are docs-declared or source-reviewed.
- The setting IDs of the exit-requirement percentage/min/max were not captured; only their source variable names, defaults and UI name are recorded.
- The bodies of many `objectDescentBegin` handlers (overlay, music, sound, animation) were read only in their names/fields; exact timing side effects beyond the values listed were not traced.
- How `LevelTransition.switchToNextLevel` consumes `targetLevel` and whether handlers may mutate it were not read; an order-specific override was therefore not documented.
- `CRACKED_FLOOR` and `CryptArena_PVP_VICTORY` call sites were not traced; `NecroDancer1.lua` was only a caller hit.
- Wiki has no level-completion API page used here; player-facing “next floor” flow is not API evidence.

## Sources read

- Docs: `modules/necro.game.character.Descent/`; `events/object/#event-objectDescentBegin`; `events/level/#event-levelComplete`; `modules/necro.game.level.CurrentLevel/#func-isFinal`; `modules/necro.game.character.Spectator/` (for `descentAllowAscent` / `descentSpectateOnCompletion` context).
- Lua: `scripts/necro/game/character/Descent.lua:39-73,85-123,124-162,164-261,263-287,623-644`; callers `scripts/necro/game/tile/LevelExit.lua:117,122`, `scripts/necro/game/spell/Spell.lua:795`, `scripts/necro/game/object/Shrine.lua:397`, `scripts/necro/game/trap/TrapInfliction.lua:37`, `scripts/necro/game/data/enemy/bosses/NecroDancer1.lua:264`; listeners `LevelTransition.lua:47`, `RunSummary.lua:429`, `SpeedrunTimer.lua:106`, `InstantReplay.lua:211`, `ExtraMode.lua:428`, `Progression.lua:404`, `Delay.lua:290`, `Player.lua:517`; `Spectator.lua:105-109,140-142,145-162,466-477`.
- Related: [Level generation](../game-mechanics/level-generation.md), [Segments](../game-mechanics/segments.md), [Spectating](../game-mechanics/spectating.md), [Run summary](../technical-concepts/run-summary.md), [Topic index](../../topic-index.md).
