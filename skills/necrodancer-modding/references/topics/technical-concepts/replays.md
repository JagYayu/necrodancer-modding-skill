---
topic: replays
title: Replays
group: technical-concepts
coverage: covered
---

# Replays

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The saved-replay subsystem: the `.necroplay` bundle, recording, listing/parsing, playback, seeking/speed controls, resource playback and the replay validator. It is not [Instant replays](instant-replays.md) (the post-death cutscene) and not a live network stream. Public modules are `necro.client.replay.Replay`, `ReplayRecorder`, `ReplayPlayer`, `ReplayControls`, `ReplaySeek`, `ReplayValidator` and `ReplayResources`; `necro.server.ServerReplay` handles the server side.

## Verified notes

### Bundle format and storage

- `.necroplay` is a binary multipart bundle, not Lua source. `Replay.parse` calls `ljBuffer.multipartDecode(replayData)`, takes a header with numeric `c` (entry count), and returns one `Replay.ParsedReplay` view per entry (scripts/necro/client/replay/Replay.lua:270-292). `saveToMemory` appends one entry: `header.c` is incremented and the result is `ljBuffer.multipartEncode({ header, serialization.cronch(metadata), serialization.cronch(data) })` (Replay.lua:305-360). Parsed entry fields (docs: `modules/necro.client.replay.Replay/#class-Replay.ParsedReplay`): `version` string, `context` LeaderboardContext or nil, `timestamp` UNIX integer, `data` raw string, optional `filename`. Header access is lazy, decoded by the metatable on first read (Replay.lua:237-268).
- A file can hold several runs. `parseFile` names entry 1 `name` and later entries `name#2`, ... (Replay.lua:294-303); `splitName` reverse-maps `#N` to an index (Replay.lua:98-117); `Replay.load(filename)` loads that indexed entry (Replay.lua:362-369).
- Two stores: `replays/favorites` (favorites) and `replays/bundles` (archive, `storage.Location.USER_DATA_TRANSIENT`) (Replay.lua:32-33). `listCategories()` returns `""` first, then the archive directories, then `favorites` (Replay.lua:119-126). `list(category)`: non-string → all archive files recursive; `""` → top level only; `favorites` → the favourite store; another string → that archive subdirectory, with the category prefix added back to results (Replay.lua:128-154). `Category.FAVORITE == "favorites"`, `Category.NONE == ""` (Replay.lua:93-96).
- Settings defaults (all in Replay.lua): extension `necroplay` (L74-79); `replay.autoSave.mode` default `ALWAYS` (L58-66); minimum auto-save length `replay.autoSave.durationThreshold` default 5 s, ADVANCED (L67-73); favourite filename format `favorites/%{year}-%{month}-%{day}_%{hour}-%{min}-%{sec}%{unique}.%{extension}` and bundled format `%{year}-%{month}/%{year}-%{month}-%{day}.%{extension}` (L80-91). `generateFilename` fills date fields from `timer.dateTime("*t", timestamp)` and retries `%{unique}` 1..100 (L162-198).

### Recording and auto-save

- `Replay.SaveTrigger` is a numeric enum: WIN=1, LOSS=2, RESET=3, RESYNC=4, MANUAL=5 (Replay.lua:35-41). The manual describes WIN as last dungeon level completed, LOSS as loss condition (typically death), RESET as quick restart / return to lobby / disconnect, RESYNC as a mod load/unload or setting change, MANUAL as saved from the run summary (docs: `modules/necro.client.replay.Replay/#enum-SaveTrigger`). `SaveMode` is a set of allowed triggers: NEVER=1 (MANUAL only), WINS_ONLY=2 (WIN+MANUAL), ALWAYS=3 (all) (Replay.lua:42-57).
- `Replay.autoSave(trigger)` checks `SaveMode.data[autoSaveMode][trigger]` and `duration > autoSaveDurationThreshold`, where `duration = max(speedrunTimer.getTime(), replayRecorder.getDuration())`. On success it saves and calls `replayRecorder.stop()` (Replay.lua:421-431). Hooks: `gameStateReset` auto-saves RESET and stops; `runComplete` decides WIN vs LOSS from `ev.summary.victory or levelLoop.getVictoryLoopID()` (Replay.lua:444-456).
- Recorder settings: `replay.recordingEnabled` default true (ADVANCED); `replay.recordChat` default false (HIDDEN) (ReplayRecorder.lua:28-42). Recording is armed on `gameStateReset`, starts on `gameStateLevel`, is skipped when the mode sets `recordReplays == false`, and is suppressed with the warning `"Client version does not match session version; suppressing replay recording"` for an early-access INITIAL_VERSION mismatch (ReplayRecorder.lua:194-225).
- `replayData` holds `resourceLog`, `players`, `levels`, `messages`, `version` (ReplayRecorder.lua:89-103). Each level record is `{ inputs = serialization.serialize(inputs or clientActionBuffer.saveReplay()), level = currentLevel.getNumber(), timeScale = room.getTempoMultiplier() }` (L119-125). `getReplayData` adds current player names and `lagLog.getLiveTickLog()` (L136-150). `finalize` serializes once; `serializeLiveReplay(autoSkip)` appends the in-progress level and stores `autoSkip` (L152-178).
- In the resource log, `DUNGEON` entries have `levels` stripped, `REPLAY` entries are dropped, and other `resourceLoaded` messages are recorded (ReplayRecorder.lua:44-77,226-230). Chat is recorded only with `recordChat` on: `timestamp = music.getMusicTime()`, `level = #levels + 1` (L231-239).
- `Replay.save(filename)` only works while the recorder is active: it appends to an existing bundle, updates `currentRunSavedReplay` to `filename` or `filename#index`, then writes the file (Replay.lua:371-394). `saveFavorite(replayData, filename)` rebuilds an entry from a parsed replay (L396-413).

### Playback, seeking and speeds

- Playback reads the `REPLAY` resource: `ReplayPlayer.getReplayData() = resources.getData(netplay.Resource.REPLAY)`; `isReady` is `type(data) == "table"`; `isActive` also requires in-game and not in lobby (ReplayPlayer.lua:44-54). A host starts a replay from a tick handler once all transfers are done and network mods are synchronised: it sets `options.replay = true` and calls `gameSession.start(options, 0)` (L116-118,167-177).
- On `gameStateLevel` the player calls `clientActionBuffer.loadReplay(serialization.deserialize(levelData.inputs))` (ReplayPlayer.lua:212-233). A replay therefore stores serialized action inputs, not code. While a replay is ready, `event.clientAddAction` sets `ev.deferTargetTurn = true` (L110-114).
- Playback auto-advances: when `turn.isLatestTurnReached()` and no transition is pending, the host calls `gameSession.goToLevel(replayPlayer.getNextLevel())`; with `autoSkip` it starts `Sound.Suppression.REPLAY_SKIP` and calls `replayControls.skipLevel()` until the target level is reached (ReplayPlayer.lua:149-165,167-206). When cleanup is pending and the REPLAY resource is gone, `event.replayEnd` fires with order `replayValidator` → `settings` → `mods` (ReplayPlayer.lua:245-251; docs: `events/replay/#event-replayEnd`).
- `ReplayControls.isController() == playerList.isHost()`. `seekForward/seekBackward(distance)` call `stateControl.seekRelative`, defaulting to `replay.playback.seekDistance` (5 s) and at least one turn's timestamp; backward is clamped at the rollback minimum turn (ReplayControls.lua:26-65). `skipLevel()` seeks to `clientActionBuffer.getLatestTurnID()` (L67-72). `setPlaybackSpeed(speed)` clamps to 0.125–3.5 (0.125–8 when `config.modPermissive` and platform-locked), writes `Netplay.RoomAttribute.TEMPO_MULTIPLIER`, then calls `stateControl.seekRelative(0)`; `getPlaybackSpeed()` reads the attribute or returns 1 (L74-86). Input is read from `controls.Misc.REPLAY_*` keys in a tick handler only while active, host, and input unblocked (L96-132).
- `ReplaySeek.perform(targetTurn)` is the seek primitive: it fires ordered `event.replaySeek` with `{paused, currentTurn, targetTurn, timeDifference = turn.getTurnTimestamp(targetTurn - currentTurn)}` (ReplaySeek.lua:31-42). Handlers adjust the animation timer, reset game sounds for negative seeks, start/stop `Sound.Suppression.SEEK`, then `turn.process()` for positive seeks or `rollback.perform(targetTurn)` for negative seeks (L50-75); camera and vision also update. Documented handler order: renderPartial, animationTimer, sound, turn, hitstop, soundEnd, camera, vision, visualUpdate (docs: `events/replay/#event-replaySeek`).
- Recorded resources are replayed from `replayData.resourceLog`: `ReplayResources` reads `RoomAttribute.REPLAY_RESOURCE_INDEX`, checks an entry's `context.level`/`context.turnID`, uploads resources host-only, and can call `clientActionBuffer.requestRollback(turnID)` when it is behind (ReplayResources.lua:52-136). Server-side, `ServerReplay` turns recorded players into PUPPET entries (attributes NAME, LOGGED_IN, READY, PUPPET, HIDDEN) and removes them on reset (ServerReplay.lua:16-79).

### Validator and CLI

- `ReplayValidator` uses a tick delay; when the replay reaches its target level and latest turn it calls `leaderboardContext.update()`, builds `{dungeonParameters, filename, validatorDuration, summary = finalRunContext, version}`, logs `"Replay validation results:\n%s"`, and writes `json.encode_lax(result)` to `replays/<output>.json` (ReplayValidator.lua:29-62). It can exit the session or return to the lobby (L54-60).
- Startup: a final command-line argument ending in `.necroplay` is read and loaded; with `--replay-validator` it also validates, and `--replay-validator-keep-open` keeps the session open (ReplayValidator.lua:78-99). The server command is `validate <filename>`, relative to the replay directory; its output is `args[1]` with `.necroplay` replaced by `.json` (L103-114).

## How to do it

1. **Inspect** with `Replay.listCategories()` + `Replay.list(category)`; parse with `Replay.parseFile(name)` and read `version`, `timestamp`, `context`, `filename`. Treat `data` as opaque input for `Replay.loadFromMemory` (Replay.lua:119-154,270-303). Do not hand-parse the binary.
2. **Load** with `Replay.load(filename)`, or `Replay.loadFromMemory(entry.data, filename)` (Replay.lua:212-235,362-369). Connected non-hosts are refused by the module itself.
3. **Drive** playback through the existing UI/`ReplayControls`; do not call `ReplayPlayer.prepareAutoStart()` yourself. Check `isActive()`, `isLevelTransitionPending()` and `isAutoStartPending()` before acting (ReplayPlayer.lua:44-71; ReplayControls.lua:55-86).
4. For replay HUDs, read `ReplayPlayer.getReplayData()`, `getLevelCount()`, `isActive()` only; do not mutate the replay table (ReplayPlayer.lua:44-108).
5. To **validate** automatically, start the game with the `.necroplay` path as the final argument plus `--replay-validator`, or use the server command `validate <filename>` (ReplayValidator.lua:78-114). Expect a `replays/*.json` file and a `Replay validation results` log line.
6. Saving is normally automatic through `runComplete`/`gameStateReset`. Call `Replay.autoSave(replay.SaveTrigger.MANUAL)` only after reading the gate above (Replay.lua:421-456).

## Minimal example

```lua
local Replay = require "necro.client.replay.Replay"

-- read-only listing/parsing; static sketch, not run in-game for this pass
for _, name in ipairs(Replay.list(Replay.Category.FAVORITE)) do
  for _, entry in ipairs(Replay.parseFile(name)) do
    local seconds = entry.timestamp -- integer UNIX timestamp
    local version = entry.version -- game version string
    local data = entry.data -- accepted by Replay.loadFromMemory(data, name)
  end
end
```

`Replay.parse` is documented as returning the list of replays contained in its input; `parseFile` returns entries and keeps the `#N` naming for multi-run files (docs: `modules/necro.client.replay.Replay/#func-parseFile`; Replay.lua:294-303). No replay was loaded or played in the live game for this pass.

## Pitfalls and review checks

- `Replay.save(filename)` silently does nothing unless `replayRecorder.isActive()`; `autoSave` stops the recorder after a successful save (Replay.lua:371-394,421-431).
- `parse()` can return an empty list for malformed data; check `parsed[index]` before passing `.data` to `loadFromMemory` (Replay.lua:270-292,362-369).
- `loadFromMemory` is rejected on a connected non-host; connection state changes who may load (Replay.lua:212-215).
- `favorites/...` names hit the favourites store, anything else the archive; `#N` selects an entry. `Replay.delete`, `save` and `openDirectory` touch the filesystem (Replay.lua:98-117,371-419,437-439).
- `ReplayPlayer` is driven by the normal run-summary/level flow. `event.replayEnd` does not fire immediately on `stop()`; it is queued through `replayCleanupPending` and fires from a later `gameStateReset` (ReplayPlayer.lua:245-258).
- Replays are inputs, not scripts: the loader calls `clientActionBuffer.loadReplay`. Do not execute or deserialize untrusted payloads in your own code (ReplayPlayer.lua:212-233).
- `ReplayValidator.initialize()` assumes a real replay session; its delay waits for `isTargetLevelReached()` and `turn.isLatestTurnReached()` (ReplayValidator.lua:29-42).
- `ReplayResources` may request a rollback while replaying resources; do not bypass its host / turnID-limit checks (ReplayResources.lua:70-136).

## Open questions

- The binary layout of `ljBuffer.multipartDecode` and `serialization.cronch` is engine-side; no cross-version migration or third-party decoder was reviewed.
- The archive directory layout per OS is mapped only through the relative storage names `replays/favorites` and `replays/bundles` (Replay.lua:32-33); the concrete disk path was not resolved.
- `event.replaySeek` handler return-value semantics beyond the built-in ordered handlers are not documented in the material read.
- No replay was recorded, loaded, played or validated in the live game during this pass; server puppet replay is source-reviewed only.

## Official-mod examples (v0.14.0 — static source review only)

- **Drift replay branches are partial.** `isReplaying()` covers `InstantReplay.isActive() or ReplayPlayer.isActive()`; replay reads ECS `Drift_car.frame`, skips car-based `renderEffects` placement and excludes InstantReplay from the camera. Its `deferRollbackTurn` override only removes a delay, not rollback; `cars` is never snapshotted. No runtime replay test. [Drift study](../../official-mod-studies/drift.md)
- **HyperRando seed via run settings.** `event.runSettingsInit` writes the seed into `ev.settings` (same stock mechanism as Randomizer); there is no replay-specific code. Whether replays restore these settings before schema regeneration was not traced. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `modules/necro.client.replay.Replay/` (ParsedReplay, SaveTrigger/SaveMode/Category, parse/parseFile text), `ReplayRecorder/`, `ReplayPlayer/`, `ReplayControls/`, `ReplaySeek/`, `ReplayValidator/`, `ReplayResources/`, `necro.server.ServerReplay/`, and `events/replay/`.
- Lua: `scripts/necro/client/replay/Replay.lua` (32-44, 58-96, 98-154, 162-198, 200-360, 362-456); `ReplayRecorder.lua` (28-42, 44-77, 89-244); `ReplayPlayer.lua` (44-108, 110-118, 131-206, 212-258, 259-278); `ReplayControls.lua` (21-86, 96-132); `ReplaySeek.lua` (14-94); `ReplayValidator.lua` (29-114); `ReplayResources.lua` (52-136); `scripts/necro/server/ServerReplay.lua` (16-79); `scripts/necro/client/ClientActionBuffer.lua` (68-88).
- No game log/observation for this pass.

Related: [Instant replays](instant-replays.md) · [Run summary](run-summary.md) · [Timing](timing.md) · [Topic index](../../topic-index.md)
