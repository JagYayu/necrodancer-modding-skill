---
topic: fast-forward
title: Fast forward
group: technical-concepts
coverage: covered
---

# Fast forward

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The client/server catch-up protocol used when a player enters a room that is already in game (or otherwise receives a state change marked `fastForward`). The client receives a queue of replay chunks over the game channel, replays them into its action buffer, and reports completion through a player attribute. It is not a player-facing playback-speed API — that is `RoomAttribute.TEMPO_MULTIPLIER` (see [Replays](replays.md)).

## Verified notes

### When it starts (server side)

- `ServerRooms.setPlayerRoom` fires `serverEnterRoom` with `{playerID, roomID, eventID = getNextEventID(), fastForward = serverRooms.getGameState(roomID).state == netplay.GameState.IN_GAME}` (scripts/necro/server/ServerRooms.lua:85-108). The outgoing `ROOM_CHANGE` message carries `fastForward = ev.fastForward and ev.eventID` and `charSelect = ev.fastForward and character == nil` (ServerRooms.lua:36-45). `ServerStateControl` includes `fastForward = ev.fastForward` in the initial `GAME_STATE` message (scripts/necro/server/ServerStateControl.lua:78-90), and marks level-change messages `fastForward = true` for players whose FAST_FORWARD_ACTIVE attribute is set (L49-56).
- `ServerFastForward` registers on `event.serverEnterRoom`. When `ev.fastForward` is set it calls `resetFastForward(playerID, eventID)` and sets `netplay.PlayerAttribute.FAST_FORWARD_ACTIVE = true`. It then builds the replay list: with a cached snapshot it calls `serverActionBuffer.getReplays(roomID, cachedSnapshot)` and marks it skippable; without one and when the joining player is not the host it calls `serverSnapshot.sendRequest(host, ...)` and uses `getReplays(roomID, snapshot.data)`, again skippable; otherwise it calls `serverActionBuffer.getReplays(roomID)` with no skippable flag (scripts/necro/server/ServerFastForward.lua:71-90).
- `initFastForward(playerID, replays, skippable)` sends, in order: an optional `{skip = true}` message, one `FAST_FORWARD` transfer per replay with label `"FF " .. i`, then `{done = true}` (ServerFastForward.lua:53-69). `resetFastForward` cancels outstanding transfers and sends `{reset = true, id = eventID, lobby = isInLobby(roomID)}` (L28-44). `serverFastForward.cancel(playerID)` clears the flag and cancels only if `serverPlayerList.isFastForwardActive(playerID)` (L46-51).
- Cancellation points: `serverLeaveRoom` → cancel the leaving player; `serverChangeGameState` to `LOBBY` or `message.reset` → cancel everyone in the room; `serverReset` clears the transfer table (ServerFastForward.lua:91-103). `ServerStateControl.resynchronizeState` skips a player who is fast-forward active (ServerStateControl.lua:15-29).

### Client-side queue semantics

- The client message handler is `FAST_FORWARD` (FastForward.lua:99-114). A `reset` message with `id == nil` calls `fastForward.cancel()`; with an id it calls `initQueue(id)` and pushes `{init = true, lobby = message.lobby}`. Non-reset messages are appended only while a queue exists; a string payload is decoded with `clientActionBuffer.deserializeReplay(message)` (L91-97,111-113).
- `event.clientChangeRoom` with `ev.fastForward` is what calls `fastForward.begin(ev.fastForward)` (FastForward.lua:222-226). `fastForward.begin(id)` only stores `fastForwardID = id` (L61-63); the queue is fed by messages (L99-114). `isActive()` is `fastForwardID ~= nil` (L79-81).
- A queue item is processable only when it is `done`/`skip`, or when all of these hold: `netClock.isSynced()`, `networkMods.isReady()`, `networkMods.isExactMatch()`, the item is `init`, the DUNGEON resource contains `levels[queueItem.level]`, and (`skipModeActive` or `turn.isLatestTurnReached()`) (FastForward.lua:120-148).
- Popping an item: `skip` sets `skipModeActive = true`; `init` fires the `fastForwardBegin` selector; `level` fires `fastForwardLevel`; `done` sets `queueComplete = true` and fires `fastForwardQueueComplete` (L150-168). `processQueue` runs only while `isActive()` and `fastForwardID == queueID`; entries after completion log a warning and are discarded (L170-180).
- Completion handshake: once the queue is complete, there is no pending game-state transition and `turn.isLatestTurnReached()`, the client sets `netplay.PlayerAttribute.FAST_FORWARD_ACTIVE = false` (only once). When the local view of that attribute shows nobody active, it calls `fastForward.complete()` (FastForward.lua:182-194). `complete()` resets all queue state first and then fires `fastForwardComplete`; `cancel()` resets and fires `fastForwardCancel` (L65-77).
- Other built-in handlers on these events: `fastForwardLevel` → `disableSkipMode` (if `ev.snapshot`), `loadFastForwardReplay` (`clientActionBuffer.loadReplay(ev.replay)` when no saved replay is active), `switchFastForwardLevel`, `loadFastForwardSnapshot`; `fastForwardComplete` → `visualUpdate`, camera snap, animation-timer reset, vision update, menu, rhythm (docs: `events/fastForward/`; FastForward.lua:204-213).
- Client lifecycle: `event.gameStateReset` cancels unless `ev.fastForward` is set; `clientDisconnect` resets; `event.renderUI` sets `ev.renderGame = false` while fast-forward is active (L214-231). `fastForwardComplete` also runs `visualUpdate.trigger()` (L201-203).
- Simulation: `Turn.getSimulationTargetTurnID()` returns `clientActionBuffer.getLatestTurnID()` while fast-forward is active, unless `skipModeActive` is set, in which case the source returns `0` (scripts/necro/cycles/Turn.lua:127-133). Read that branch before relying on fast-forward timing.

### Event handlers and module surface

- Documented `event.fastForwardBegin` handlers: `gameState enterPausedGame`. `fastForwardCancel`: `gameState removePendingFastForwardGameStates`. `fastForwardQueueComplete`: `gameState` (unused). `fastForwardLevel`: `skip disableSkipMode`, `gameState switchFastForwardLevel`, `replay loadFastForwardReplay`, `snapshot loadFastForwardSnapshot`. `fastForwardComplete`: `replay processReplayCompletion`, `visualUpdate performVisualUpdate`, `camera snapCameraToTarget`, `animations resetAnimationTimer`, `vision updateVisMapInstantly`, `menu openPauseMenu`, `rhythm updateRhythm` (docs: `events/fastForward/`).
- Documented client functions: `reset`, `begin(id)`, `complete`, `cancel`, `isActive`, `isQueueComplete`, `isProcessingQueue`, `isSkipModeActive` (docs: `modules/necro.client.FastForward/`, bodies empty). Server docs list only `cancel(playerID)` (docs: `modules/necro.server.ServerFastForward/`), plus `ServerPlayerList.isFastForwardActive`.

## How to do it

1. Treat this as a network catch-up subsystem, not a speed hack. Do not call `fastForward.begin/complete` to skip gameplay; the only entry is the server's `serverEnterRoom` path and the client's `clientChangeRoom` (ServerFastForward.lua:71-90; FastForward.lua:222-226).
2. For read-only UI, use `isActive()`, `isQueueComplete()`, `isProcessingQueue()` and `isSkipModeActive()`; all are simple state reads (FastForward.lua:79-89,116-118).
3. To refresh cosmetic state after catch-up, hook `event.fastForwardComplete` using a known order key. Built-ins use the orders listed in the docs (replay, visualUpdate, camera, animations, vision, menu, rhythm) — pick one or add after them (docs: `events/fastForward/`).
4. After a fast-forward level change, `fastForwardLevel` gives you `ev.replay` and `ev.snapshot`; the built-in handler loads `ev.replay` into the action buffer only when no saved replay is playing (FastForward.lua:204-213).
5. Server-side mods should check `serverPlayerList.isFastForwardActive(playerID)` before treating a player as normally present; the server adds/removes that attribute itself (ServerFastForward.lua:71-89; ServerStateControl.lua:49-56).

## Minimal example

```lua
local FastForward = require "necro.client.FastForward"

-- read-only status query; static sketch, not run in-game for this pass
local function isCatchingUp()
  return FastForward.isActive() and FastForward.isProcessingQueue()
end

-- a post-catch-up hook for cosmetic refresh only
event.fastForwardComplete.add("MyMod_afterFastForward", "menu", function(ev)
  -- restore HUD/visual state here; do not mutate gameplay state
end)
```

The query functions are documented (`modules/necro.client.FastForward/`); the `menu` order key exists in the documented `fastForwardComplete` handler list (docs: `events/fastForward/`). No fast-forward session or multiplayer join was exercised in the live game for this pass.

## Pitfalls and review checks

- Do not confuse fast-forward with `RoomAttribute.TEMPO_MULTIPLIER` or `TimeScale` regions. Fast-forward replays buffered actions to catch up after joining; playback speed changes the replay clock (ReplayControls.lua:74-86).
- `fastForwardID` is set only after `clientChangeRoom` gives it an id, while queue data can arrive earlier via `FAST_FORWARD` messages (FastForward.lua:99-114,222-226). Do not assume `isActive()` immediately follows the first message.
- The queue is strictly ordered and blocks on network/mods/resources/turn progress (L120-148); queue items after `done` are discarded with a warning (L170-180).
- `fastForwardComplete` is a client-local event but it follows the attribute handshake with other players; do not treat it as a server-authoritative save point. The client's handler and the server's cancel paths both exist (L182-194; ServerFastForward.lua:91-100).
- Server and client helpers have different surfaces: the client exports many state helpers, the server docs expose only `cancel` (docs pages above). Calling the wrong side's module is a review failure.
- The manual has no prose for these functions; the module is effectively documented by signature. Prefer the source lines cited here and validate with a two-client test if you change the flow.
- `skipModeActive` makes `turn.getSimulationTargetTurnID()` return 0 in the source branch quoted above (Turn.lua:127-133); don't derive gameplay rules from that value without reading the whole flow.

## Open questions

- No end-to-end fast-forward join was exercised in a live multiplayer session here; queue timing, stalls and cancellation races are source-reviewed only.
- Event field lists for `fastForward*` events are not given in the generated docs beyond the handler table; use the source reads cited above to see what built-ins consume.
- Whether adding a handler to `fastForwardBegin/Level/Complete` from a regular mod is supported is not stated in the manual; the built-ins do it (FastForward.lua:15-38).
- The exact meaning of the `0` branch for `skipModeActive` in `Turn.getSimulationTargetTurnID` is not explained by a comment or documentation.

## Sources read

- Manual: `modules/necro.client.FastForward/`, `modules/necro.server.ServerFastForward/`, `events/fastForward/`, `modules/necro.server.ServerPlayerList/#func-isFastForwardActive`.
- Lua: `scripts/necro/client/FastForward.lua` (whole file); `scripts/necro/server/ServerFastForward.lua` (whole file); `scripts/necro/server/ServerRooms.lua` (36-45, 85-108); `scripts/necro/server/ServerStateControl.lua` (15-29, 49-56, 78-90); `scripts/necro/cycles/Turn.lua` (127-133).
- No game log/observation for this pass.

Related: [Networking](networking.md) · [Synchronization](synchronization.md) · [Multi-room servers](multi-room-servers.md) · [Topic index](../../topic-index.md)
