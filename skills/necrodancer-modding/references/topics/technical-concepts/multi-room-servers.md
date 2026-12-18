---
topic: multi-room-servers
title: Multi-room servers
group: technical-concepts
coverage: covered
---

# Multi-room servers

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The server-side room registry: several independent lobbies on one server, each with its own player list, host, game state, attributes, resources and (for mods) room attributes. A "room" here is a server lobby — not a dungeon tile room. Most gameplay mods never touch this; server/multi-lobby mods and clients reading room attributes do. Client API is `necro.client.Room`; server API is `necro.server.ServerRooms` plus the `server*Room*` events.

## Verified notes

### Client view: `necro.client.Room`

- `roomAttributes` is a shared table filled by `ROOM_ATTRIBUTE` messages (scripts/necro/client/Room.lua:12,43-53). `getAttribute(key)` returns its value (nil if missing) (L23-25). `setAttribute(key, value)` acts only if `playerList.isHost() and gameClient.isConnected()` and the value is different (or is a table): it sends a reliable `Netplay.MessageType.ROOM_ATTRIBUTE` `{key, value}` on `Channel.GAME`, then updates the local table and fires `event.clientRoomAttribute` via an enum selector on `netplay.RoomAttribute` (L10,14-21,27-35). A non-host call therefore does nothing silently.
- `getTempoMultiplier()` returns the numeric `RoomAttribute.TEMPO_MULTIPLIER` or 1 (L37-41). On `gameStateEnterLobby`, the client resets TEMPO_MULTIPLIER to nil, sets PLAYER_LIST_RETENTION false and INITIAL_VERSION to the session version; leaving the lobby sets retention true and refreshes INITIAL_VERSION (L54-62). Disconnect clears all attributes and fires reset entries (L63-74). Session lock sets/clears READ_ONLY_SETTINGS (L75-82).
- The incoming `ROOM_ATTRIBUTE` message is `message[1] = key`, `message[2] = value`; a nil key clears every known attribute locally (L43-53). Server-side code sends one attribute per player entering (ServerRooms.lua:252-256) and skips attributes marked `private` (L206-213).

### Server registry: `necro.server.ServerRooms`

- State is `rooms[roomID]` with `players`, `attributes`, `gameState`, `host`, `resources`; globals `nextRoomID`, `nextEventID`, `defaultRoomID` (scripts/necro/server/ServerRooms.lua:11-14,148-161). `getRoom` throws `"Attempt to access non-existent room with ID '<id>'"` (L26-34); some getters (`getAttribute`, `isValidRoom`) are safe for unknown ids (L65-67,225-231).
- `createRoom()` builds `parameters = {}`, fires `serverEvents.fireEvent("createRoom", parameters)`, and returns `parameters.roomID` (L69-75). The `serverCreateRoom` handler `createRoomEntry` assigns `ev.roomID = nextRoomID`, creates `{retainPlayers=false, players={}, attributes={}}`, and increments the counter (L281-289). `deleteRoom(roomID)` fires `serverDeleteRoom` only for a valid room (L77-83); its handlers move players to the default room (unless deleting the default room, which only logs a warning) and then remove the entry (L290-307).
- `setPlayerRoom(playerID, roomID)` returns early if unchanged; otherwise fires `serverLeaveRoom` for the old valid room (with a fresh `eventID`), then `serverEnterRoom` for the new valid room with `{playerID, roomID, eventID, fastForward = gameState.state == netplay.GameState.IN_GAME}` (L85-108). `sendPlayerToDefaultRoom(playerID)` creates the default via `createRoom()` when invalid and then sets the player's room (L110-116).
- Room membership: `playersInRoom` returns a copy, `isEmpty` checks `players[1] == nil`, `playersInRoomIncludeDisconnected` filters by `PlayerAttribute.ROOM_ID`, and `playersInRoomExcept` removes one id (L126-146). `getResources(roomID)` lazily creates `{current = {}, log = {}}` (L148-161).
- Host: `setHost` updates and broadcasts a `HOST_CHANGE` (L163-171); `getHost` reads it (L173-175); `assignHostIfNeeded(roomID)` fires `serverAssignHost` with `{playerIDs, roomID}` if the current host is missing, disconnected, or no longer in that room, then stores `ev.playerID` (L177-196). The `serverAssignHost` handlers filter out non-participants and choose `ev.playerIDs[1]` (L321-330). Player-id changes also update the room's player list and host mapping (L331-348).
- Game state: `setGameState`/`getGameState` store the room's state table (L198-204); `serverCreateRoom` initialises it to `{state = UNINITIALIZED, time = serverClock.getTime()}` (L91-96). `setDefaultRoomID`/`getDefaultRoomID` (L57-63), `playersInRoom`/`isEmpty`/`listRooms` (L237-239).

### Attributes, messages and state hooks

- `serverRooms.getAttribute(roomID, key)` / `setAttribute(roomID, key, value)` read and write `room.attributes[key]`; `setAttribute` stores and calls `sendRoomAttribute` to all players in the room (L225-235). `setAndSendRoomAttribute` also runs `cleanUpDisconnectedPlayers()` when PLAYER_LIST_RETENTION becomes false (L215-223). `sendRoomAttribute` skips any key whose `netplay.RoomAttribute.data[key].private` is true — private means server-side only, never broadcast (L16-24,206-213).
- Incoming client `ROOM_ATTRIBUTE` messages are accepted only from `serverPlayerList.isHost(ev.playerID)`; the room is derived from that player. The target is everyone in the room except the sender. A nil key clears every existing attribute (L349-363).
- `serverEnterRoom` hooks, in order (docs `events/server/#event-serverEnterRoom` and source L246-265): room-change packet, add player to the room list, send all room attributes, assign host / send host update, set the player's `ACTIVE_ROOM_ID` and `ROOM_ID` attributes. Further built-in orders visible in the docs: localCoop, playerList, roomPacket, roomPlayerList, roomAttributes, host, gameState (sendCurrentGameState), resources (transferAllResources), fastForward (initFastForward).
- `serverLeaveRoom` (L266-280) sends the room-change packet, removes the player, resets the player's room attributes by sending a nil key (`sendRoomAttribute(nil, nil, player)`), reassigns the host and clears `ACTIVE_ROOM_ID`. `serverDeleteRoom`, `serverAssignHost`, `serverChangePlayerID`, `serverLogIn` (joins ev.roomID / ROOM_ID attribute else default), `serverDisconnect` (removes), and `serverSessionSave`/`serverSessionLoad` (persists rooms, nextRoomID, defaultRoomID) are registered at L281-373.
- `serverCreateRoom` also has built-in orders `actionBuffer createActionBuffer` and `gameState assignInitialGameState`; `serverDeleteRoom` has `actionBuffer deleteActionBuffer` and `snapshotCache resetSnapshotCache` (docs). Client `event.clientChangeRoom` orders include `actionBuffer resetActionBuffer`, `gameState resetGameState`, `mods markRemoteModsUnloaded`, `fastForward beginFastForward`, `resources updateResourceVersions`; `event.clientRoomAttribute` has `clearSynchronizerCache`, `cutsceneStatus`, `updateAnimationTimeScale`, `updateSpectatorHUD` (docs).

### Room attribute enum and extending it

- `netplay.RoomAttribute = enum.protocol({...})` defines `CHECKSUM=2, CUTSCENE=4, INITIAL_VERSION=10, LEVEL_SEQUENCE=8, PLAYER_LIST_RETENTION=3, READ_ONLY_SETTINGS=5, REPLAY_RESOURCE_INDEX=7, RESUME_COUNT=11, RUN_SUMMARY_SYNC=9, TEMPO_MULTIPLIER=1, INPUT_LOCK_THRESHOLD=6` with `private=true` on INPUT_LOCK_THRESHOLD (scripts/necro/network/Netplay.lua:133-147). The generated enum page lists the human descriptions and the extra `NecroEdit_*` keys (docs: `modules/necro.network.Netplay/#enum-RoomAttribute`).
- Mods extend the protocol enum at load time. NecroEdit's real example: `necroEdit.RoomAttribute = { PARENT_ROOM_ID = netplay.RoomAttribute.extend("Parent"), ROOT_ROOM_ID = netplay.RoomAttribute.extend("Root"), ..., UNDO_REDO = netplay.RoomAttribute.extend("UndoRedo", enum.data {private = true}), LEVEL_DATA = netplay.RoomAttribute.extend("LData"), ... }` (mods/NecroEdit/NecroEdit.lua:79-95). The generated docs show the resulting prefixed keys such as `NecroEdit_LData` / `NecroEdit_UID`. Private data such as `UNDO_REDO` uses `enum.data {private = true}` and stays server-side; ordinary attributes are broadcast (L79-95; ServerRooms.lua:206-213).

## How to do it

1. Decide whether you need multiple server lobbies at all; map room data (`dungeonLoader`, secret rooms) is unrelated to `ServerRooms`.
2. For **server-side** logic, call `ServerRooms` helpers from server events and listen to the fired events (`serverCreateRoom`, `serverEnterRoom`, `serverLeaveRoom`, `serverDeleteRoom`, `serverAssignHost`, `serverChangeGameState`). Use `createRoom()` and read `parameters.roomID` from the event result rather than inventing ids (ServerRooms.lua:69-75,281-289).
3. For a **client HUD/read**, use `Room.getAttribute(key)` and `Room.getTempoMultiplier()`. Remember `setAttribute` only has effect on a connected host; clients receive updates via `clientRoomAttribute`/`ROOM_ATTRIBUTE` (Room.lua:27-53).
4. Register custom room attributes at load time with `netplay.RoomAttribute.extend("Suffix")` (and optional `enum.data {private = true}`); prefix your own storage names, e.g. `MyMod_ready = netplay.RoomAttribute.extend("Ready")` (pattern from NecroEdit.lua:79-95). Handle missing values (nil) for players who have not set them.
5. If you must send a room attribute for a test, be the connected host; a client call without host state silently fails (Room.lua:28).
6. Test with at least two clients and a real server/temporary host; a single-player session cannot exercise Room/socket paths.

## Minimal example

```lua
local netplay = require "necro.network.Netplay"
local room = require "necro.client.Room"

-- top level / load time: add a mod room attribute (unverified in a live session)
local MY_READY = netplay.RoomAttribute.extend("Ready")

-- inside a host-side handler:
-- room.setAttribute(MY_READY, true)
-- on any client (value arrives from the server, or nil):
local ready = room.getAttribute(MY_READY)
```

The `extend` call pattern is from `mods/NecroEdit/NecroEdit.lua:79-95`; `setAttribute`/`getAttribute` contracts are from `Room.lua:23-35`. The snippet is a static sketch (not executed) and does not create or join a room.

## Pitfalls and review checks

- "Room" here means a server lobby, not a dungeon room or map region; do not pass map-room ids to `ServerRooms`.
- `Room.setAttribute` sends only when the caller is host and connected, and after that updates the local table; calling it from a client is a silent no-op (Room.lua:27-35).
- Attributes marked `private` in the enum are never sent by the server (ServerRooms.lua:206-213); do not expect clients to see them. Other attribute values are visible to every player in the room.
- `serverRooms.getAttribute` tolerates unknown room ids (returns nil) but `getRoom` throws for missing ids; check `isValidRoom(roomID)` before calling membership helpers (ServerRooms.lua:57-67,26-34).
- `playersInRoom` returns a copy: modifying it does not change server state (L126-128). Host can change at any time; do not cache the host id across lifecycle events (L163-196,321-348).
- Deleting the default room while it has players only logs a warning and returns before the player moves or the entry is removed (ServerRooms.lua:290-307). Treat the default room as undeletable.
- The whole `rooms` table, including its `attributes`, is persisted by `serverSessionSave` (L364-373), so a stale value can survive a session save/load; explicitly set or clear your attributes.
- No multi-client server test was run for this pass; a single-player session cannot validate the protocol.

## Open questions

- Exact room create/join payload ordering beyond the handler orders in the docs was not observed at runtime; `serverCreateRoom` parameters are created empty and filled by handlers (ServerRooms.lua:69-75,281-289).
- How the dedicated server chooses to create/delete rooms (the lobby manager) was not reviewed; only the registry is documented here.
- No multi-client server test was run for this topic; room attribute sync, private attributes and host reassignment are source-reviewed only.

## Sources read

- Manual: `modules/necro.client.Room/`, `modules/necro.server.ServerRooms/`; anchors `events/server/#event-serverCreateRoom`, `#event-serverEnterRoom`, `#event-serverLeaveRoom`, `#event-serverDeleteRoom`; `events/client/#event-clientChangeRoom`, `#event-clientRoomAttribute`; `modules/necro.network.Netplay/#enum-RoomAttribute`.
- Lua: `scripts/necro/client/Room.lua` (whole file, 1-84); `scripts/necro/server/ServerRooms.lua` (1-375); `scripts/necro/network/Netplay.lua` (133-147); `mods/NecroEdit/NecroEdit.lua` (79-95).
- No game log/observation for this pass.

Related: [Networking](networking.md) · [Multiplayer](multiplayer.md) · [Fast forward](fast-forward.md) · [Topic index](../../topic-index.md)
