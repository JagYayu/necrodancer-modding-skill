---
topic: run-summary
title: Run summary
group: technical-concepts
coverage: covered
---

# Run summary

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

`RunSummary` records created when a run or level ends: the fields, the pending/decisive/final sequence, how the post-game screen and instant replay are opened, and the `event.runComplete` ordering. Use this for win/loss overlays, statistics and understanding what is safe to read. See [Replays](replays.md), [Instant replays](instant-replays.md) and [Timing](timing.md).

## Verified notes

- **Manual class (`docs: modules/necro.client.RunSummary/`).** Fields: `playerID` (nil for the whole-game summary), `level` (sequential level number), `turnID`, `instantReplayTurnID`, `instantReplayPerspective` (entity ID to follow in replay), `victory`, `autoDismiss` (dismiss the prompt immediately and show the result menu), `duration` (speedrun timer seconds), `score`, `killerName` (string), `killerID` (numeric ID of the killer name string, for the “Killed by” leaderboard column) and `killerType` (entity name). Documented functions: `addSummary`, `removeSummary`, `getPlayerSummary`, `getGlobalSummary`, `getPendingSummary`, `getActiveSummary`, `getDecisiveSummary`, `getFinalSummary`, `isDismissed`, `checkFinalization(notifyHost)`, `dismiss(summary)`, `showPostGameScreen(summary)`. The source sometimes returns `false`/nil where the doc return type says `RunSummary`.
- **State and ordering (`scripts/necro/client/RunSummary.lua`, 489 lines).** `playerSummaries = snapshot.runVariable({})` at line 54 is keyed by playerID, with the whole-game summary at key `0`. Cached locals `pendingSummary`, `decisiveSummary`, `finalSummary` are at 56; dismissal/touch state at 58-61. The `event.runComplete` ordered selector (41-52) runs handlers in this order: `statistics`, `personalStats`, `progression`, `loop`, `winStreak`, `leaderboardSubmission`, `menu`, `autoDismiss`, `autoSave`, `replaySave`. `enableSkipKey` is the user setting `replay.instant.allowSkip` (default true, 66-75). `isBefore` (101-105) compares `level` then `turnID` against a default `{level=-1, turnID=-1}` (96-99).
- **Adding and reading.** `addSummary` (127-135) fills defaults from `currentLevel.getSequentialNumber()`, `turn.getCurrentTurnID()`, `runScore.getTotalScore()` and `speedrunTimer.getTime()`, stores at `playerSummaries[summary.playerID or 0]` and clears the cache. `removeSummary` 137-141; `getPlayerSummary` 143-145; `getGlobalSummary` 147-149 returns `playerSummaries[0]`. `getPendingSummary` (151-161) is cached: `playerSummaries[0]` or the resolved summary for the target players; it returns `false` when there is no summary, instant replay is active, or the summary is not after the last dismissed one. `getActiveSummary` (163-165) is the same without the dismissal check. `getDecisiveSummary` (167-177) is cached `playerSummaries[0] or resolveApplicableSummary(getAllPlayerIDs())`; `getFinalSummary` (179-181) is the local `finalSummary` (nil until sequence sync). `isDismissed(summary)` (183-189) is `not isBefore(dismissedSummary, summary)`, or `not getPendingSummary()` with no argument.
- **Which players count.** `getTargetPlayerIDs` (92-94) is all player IDs when `replayPlayer.isActive()`, otherwise `localCoop.getLocalPlayerIDs()`; `getAllPlayerIDs` (82-90) comes from `player.getPlayerEntities()` (`controllable.playerID`). `resolveApplicableSummary` (107-125) needs a summary for every such player and returns the latest one.
- **Finalisation handshake.** `isReadyToFinalize` (199-201) requires a decisive summary, no `finalSummary`, no replay player, no cutscene and no `RUN_SUMMARY_SYNC` attribute for this level (`getFinalSequenceSync`, 191-197, checks `uid == currentLevel.getUniqueID()`). `checkFinalization` (203-218): the host sets `room.setAttribute(netplay.RoomAttribute.RUN_SUMMARY_SYNC, {uid=currentLevel.getUniqueID(), sequence=clientActionBuffer.initiateSequenceSync()})`; a non-host with `notifyHost` sends reliable `netplay.MessageType.LEVEL_COMPLETION_HINT` with `{turnID=summary and summary.turnID}`. The `updateRunSummary` tick handler (333-365) calls `checkFinalization` once the decisive summary is old enough (283-289; multiplayer uses a 2-second delay), and when `clientActionBuffer.checkSequenceSync(finalSync)` succeeds it runs `turn.process(clientActionBuffer.getLatestTurnID())`, sets `finalSummary = computeDecisiveSummary() or false`, releases the sequence sync, then fires `runCompleteSelector.fire({summary=finalSummary})`. If no summary results it logs `Sequence sync did not yield a decisive run summary. Possible desync?` and finishes `instantReplay.resumeAfterInterruption()`.
- **Dismissal and the post-game screen.** `dismiss` (220-232) takes a summary or the pending one; if it is newer than the last dismissed it calls `checkFinalization(true)`, stores `dismissedSummary`, clears caches and returns true. `showPostGameScreen` (234-249) calls `dismiss(summary)` first, then starts instant replay when enabled and not auto-skipped (`instantReplay.start(nil, summary.instantReplayTurnID or summary.turnID, not localCoop.isLocal(summary.playerID) and summary.playerID or nil, summary.instantReplayPerspective)`), and opens `menu.open("runSummary", {summary=utils.fastCopy(summary), final=utils.fastCopy(decisive)})`. The `processRunSummaryInput` tick (303-332) reacts to `summary.autoDismiss`, the deferred auto-dismiss (not during fast-forward) or the dismiss key (SELECT, THROW or mobile touch release, 275-277), with a WinStreak auto-restart branch; otherwise the skip key (PAUSE, `enableSkipKey`) goes to the post-game screen when a decisive summary exists or dismisses otherwise.
- **Where summaries come from.** `event.objectDeath.add('handleRunSummary', {filter='controllable', order='runSummary'}, ...)` (374-399): for a non-zero playerID and `ev.runSummary ~= false` it builds `killerName` (named-killer format or `kill.getKillerName`), `killerID = textPoolKillerName.getIDForName(...)`, `killerType = ev.killer.name`, and calls `addSummary` with `instantReplayPerspective = ev.killer.id`, `instantReplayTurnID = turn.getCurrentTurnID() + turn.getTurnIDForTime(1.5)`, and cumulative-level + current completion duration (396). `event.levelComplete` handler `winScreen` (429-441) adds `{autoDismiss=true, victory=true, duration=...}` without a playerID → the global key 0. `objectSpawn`/`objectRespawn` clear summaries (413-428).
- **Resets and other hooks.** `gameStateReset` (442-452) clears dismissal/final/auto-dismiss state and cache and clears `RUN_SUMMARY_SYNC` unless fast-forward; `gameStateLevel` (453-458) sets `antiSavePending = config.autoSaveEager` and clears cache; `snapshotLoad` clears the cache (459-461). The `event.runComplete` handler `autoDismissFastForwardRunSummary` (462-469) sets `autoDismissPending=true`, closes all menus and unpauses when fast-forward is active. `clientRequestRestart` (470-474) clears `checkLevelSuppression` when a decisive summary exists. `leaderboardContextUpdate` (475-487) marks `ev.context.final=true` and fills `ev.context.completion` (`score`, `duration`, `victory`, `killerName`, `killerID`, `killerType`) from the decisive summary during replay or `getFinalSummary()` otherwise. When a decisive summary exists, the anti-save flag deletes the auto-save (338-342).

## How to do it

1. Read, do not write. Use `getPlayerSummary(playerID)` for a specific player, `getGlobalSummary()` for the whole-game entry (key `0`, typically set by a victory), `getPendingSummary`/`getActiveSummary` while the prompt is due, and `getFinalSummary` only after the finalisation handshake. Always handle `nil` and `false`.
2. To add display or statistics at run completion, register an `event.runComplete` handler and use `ev.summary`. Pick an order bucket from the selector's list (`RunSummary.lua:41-52`); do not add work before the built-in `statistics` handlers unless you know the dependencies.
3. To show a custom post-game overlay, hook your own UI around the `runSummary` menu; do not call `showPostGameScreen` again (it will also dismiss and start instant replay).
4. Do not call `addSummary` from a mod to fabricate a result. The normal `objectDeath` and `levelComplete` handlers populate it; a fabricated summary can reach leaderboard context and the replay flow.
5. In multiplayer, wait for the finalisation handshake: `finalSummary` and `event.runComplete` are only produced after sequence sync. Never treat `getDecisiveSummary` as the final record.

## Minimal example

```lua
local runSummary = require("necro.client.RunSummary")

event.runComplete.add("myMod_showFinalScore", "leaderboardSubmission", function(ev)
    local summary = ev.summary
    if summary and summary.victory then
        -- display only: summary.score, summary.duration
    end
end)
```

The handler signature follows `runCompleteSelector.fire({summary=finalSummary})` (RunSummary.lua:355-357); the snippet was not exercised in a live run in this pass.

## Pitfalls and review checks

- Getters return `false` or nil in several states despite the manual's declared return type. Guard every read; `getFinalSummary()` is nil before finalisation.
- `getPendingSummary` is influenced by dismissal and instant replay; `getDecisiveSummary` includes all players and may wait for a missing per-player summary.
- Do not mutate a returned summary: `playerSummaries` is a snapshot run variable and copies are what the menu receives (`utils.fastCopy`).
- `playerID` is nil on a whole-game summary (stored at key 0); per-player death summaries have a playerID and immediately precede finalisation.
- `event.runComplete` is the ordered selector's event; the built-in order matters. Insert after `leaderboardSubmission` only if your output needs submission results.
- `instantReplayTurnID`/`instantReplayPerspective` belong to the replay flow, not to your timing logic. `showPostGameScreen` may already have started a replay.

## Open questions

- The manual's return types (`RunSummary` vs `RunSummary|false`) and the source's `false` sentinels are not fully aligned; follow the source checks above.
- No post-game summary test or multiplayer finalisation run was performed in this research pass.

## Sources read

- Manual: `modules/necro.client.RunSummary/`.
- Lua: `scripts/necro/client/RunSummary.lua:41-105,127-249,251-365,374-489`.

Related: [Replays](replays.md) · [Instant replays](instant-replays.md) · [Timing](timing.md) · [Topic index](../../topic-index.md)
