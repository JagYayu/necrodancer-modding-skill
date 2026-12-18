---
topic: multiplayer
title: Multiplayer
group: technical-concepts
coverage: covered
---

# Multiplayer

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Player-list and lobby-facing state for online sessions: local player id, host, connection state, per-player attributes, ready state and lobby-update events. It is distinct from [Networking](networking.md) (transport and messages) and [Synchronization](synchronization.md) (simulation consistency).

## Verified notes

- **Manual surface.** `docs: modules/necro.client.PlayerList/` lists 17 functions: `getPlayerList`, `getCrossRoomPlayerList`, `verifyAllPlayers(func)`, `isValidPlayerID(playerID)`, `isConnected(playerID)`, `getName(playerID)`, `getLatency(playerID)`, `getRoomID(playerID)`, `getCharacter(playerID)`, `isReady(playerID)`, `setAttribute(key, value)`, `getAttribute(playerID, key)`, `allPlayersReady()`, `getLocalPlayerID()`, `isHost(playerID)`, `getHostPlayerID()` and `lookUpByPeerID(peerID)`.
- **What the list functions return (source-reviewed).** `scripts/necro/client/PlayerList.lua:21-34`: `getPlayerList()` returns a cached, sorted array of playerIDs restricted to players in the local room (`getRoomID(playerID) == getRoomID()`); `getCrossRoomPlayerList()` (36-38) returns all sorted playerIDs across rooms. `verifyAllPlayers(func)` (46-56) returns `false` on the first falsy result, otherwise `true`. `getPlayerAttribute` (40-44) defaults to the local player. `isValidPlayerID` is a lookup in the `players` table (66-68); `isConnected` reads `CONNECTED` (70-72); `getLatency` reads `LATENCY` (103-105); `getRoomID` reads `ROOM_ID` (107-109); `getCharacter` reads `CHARACTER` (111-113); `isReady` reads `READY` (115-117).
- **Names and host.** `getName` (78-101) applies the profanity filter/name visibility setting and falls back to the character name or `"Player"`; with 3 or more players it appends ` #id`. `getLocalPlayerID` (143-145) returns the cached local id. `isHost(playerID)` (147-149) compares `hostPlayerID` with `playerID or getLocalPlayerID()`; `getHostPlayerID` is 151-153. `lookUpByPeerID(peerID)` (155-173) maps a peer id to a playerID and returns `false` for ambiguous mappings.
- **Attributes are network state.** `PlayerList.setAttribute(key, value)` (119-126) does nothing when the network client is not connected; otherwise it calls `client.sendReliable(netplay.MessageType.PLAYER_ATTRIBUTE, {key, value}, netplay.Channel.GAME)`. `getAttribute(playerID, key)` is at 128-130. Inbound `PLAYER_ATTRIBUTE` (216-227) writes `players[playerID][key] = value` then fires `clientPlayerListSelector.fire({playerID, key, value}, key)`; `PLAYER_ATTRIBUTE_LIST` (239-262) replaces the attribute table and fires per changed key; `LATENCY_LIST` is 263-271 and the general `clientPlayerList` handler clears the sorted/ready caches (272-275). Thus a local setAttribute is a request to the server; do not read it back as if it were immediate local state (source-inferred).
- **Player lifecycle.** `event.clientLogIn` sets `localPlayerID` from `ev.playerID` (`PlayerList.lua:194-202`); `clientConnect`/`clientDisconnect` clear player-list caches and reset `localPlayerID`/`hostPlayerID` (210-215); `event.clientMessage` for `HOST_CHANGE` sets `hostPlayerID` (207-209). `allPlayersReady()` (132-141) is a cached `verifyAllPlayers` over `READY or SPECTATING`.
- **Documented attribute enum.** `docs: modules/necro.network.Netplay/` (`PlayerAttribute`) includes `ID=1`, `CONNECTED=2`, `LOGGED_IN=3`, `CLIENT_ID=4`, `REJOIN_TOKEN=5`, `ROOM_ID=6`, `ACTIVE_ROOM_ID=7`, `NAME=8`, `LATENCY=9` (round-trip ms), `CHARACTER=10`, `INIT_CHARACTER=11` (deprecated), `READY=12`, `RESOURCE_VERSIONS=13` (must match to start), `FAST_FORWARD_ACTIVE=14`, local-co-op parent/child entries 15-17, `MOD_HASHES=18` (must match to start), `HIDDEN=19`, `PEER_ID=20`, `PUPPET=21`, `SPECTATING=22`, `CUTSCENE_SKIP=23`, `INPUT_LOCKED=24`, `DEBUG_CONSOLE_USED=25`, `PLATFORM_ID=26`, `STATISTICS=27`, `AUTO_SPECTATE_PENDING=28`, `OCCUPY_SLOT=29`, `SESSION_SECRET=30`, `PING_COOLDOWN=31`, `NATIVE_PLATFORM_TYPE=32`, `NATIVE_PLATFORM_ID=33`, `USER_INTERACTION_ID=34`, `ALTERNATE_RHYTHM=35`, `BADGE_OVERRIDE=36`, and string-keyed `CharacterSkins_SKIN`.
- **Attribute metadata.** In `scripts/necro/network/Netplay.lua:60-132` the enum entries mark `CHARACTER`, `READY`, `RESOURCE_VERSIONS`, `FAST_FORWARD_ACTIVE`, `MOD_HASHES`, `SPECTATING`, `CUTSCENE_SKIP`, `DEBUG_CONSOLE_USED`, `STATISTICS`, `NATIVE_PLATFORM_TYPE`, `NATIVE_PLATFORM_ID`, `USER_INTERACTION_ID`, `ALTERNATE_RHYTHM` as `user=true`; `ID`, `CLIENT_ID`, `REJOIN_TOKEN`, `SESSION_SECRET` are `private=true`. Do not write keys that the game treats as server/private state.
- **Lobby update event.** `docs: events/lobby/` documents `event.lobbyUpdatePlayers`, with order keys under `players: addSameRoomPlayers` and `spectators: removeSpectators`, `CharacterSkins_showCharacterSkins`. Source `scripts/necro/client/CharacterSelector.lua:276-289` fires the handler with `ev = {players={}, spectators={}, playerData={}}`, then reads back `ev.players`, `ev.spectators`, `ev.playerData` and `ev.headerTextOverride`. Built-in handlers (1128-1141) append `playerList.getPlayerList()` to `ev.players` and move `HIDDEN`/spectating players to `ev.spectators`. Treat the event as a builder that is populated by multiple handlers, in order.
- **Readiness gate.** `CharacterSelector.isReadyToStart()` (`CharacterSelector.lua:291-293`) requires `(singlePlayer.isActive() or playerList.allPlayersReady())` **and** `resources.allTransfersDone()` **and** `networkMods.allModsSynchronized()`. Use that combined predicate when deciding whether your lobby-side flow may start.
- **Other modules.** Generated pages exist for `MultiplayerMenu`, `MultiplayerReportMenu`, `PlayerListHUD`, `Lobby` and a server-side `necro.server.ServerPlayerList`. `SinglePlayer.isActive` is the documented single-player predicate (used by debug code at `DebugEval.lua:16-32`) rather than guessing from mode strings.

## How to do it

1. Use `PlayerList.getLocalPlayerID()` for local selection and `PlayerList.getPlayerList()` for the same-room list. Never treat a playerID as an entity id or assume it is stable outside the connection.
2. For lobby UI, read `getName`, `isConnected`, `isReady`, `getCharacter`, `getHostPlayerID`; `isHost(playerID)` takes a playerID (defaults to the local player). Use `getCrossRoomPlayerList()` only when you need the server-wide list.
3. If your flow needs shared lobby state, set it through `PlayerList.setAttribute(key, value)` and react to the inbound attribute update rather than assuming success synchronously. `allPlayersReady()` is cached; use the full readiness gate above for a start decision.
4. Hook `event.lobbyUpdatePlayers` for display-only additions to the lobby list; remember handlers append to `ev.players`/`ev.spectators`, so do not reset those tables.
5. Keep lobby code out of simulation: player attributes are per-session metadata. For gameplay state use snapshots and [Synchronization](synchronization.md) guidance.

## Minimal example

```lua
local playerList = require("necro.client.PlayerList")

local playerID = playerList.getLocalPlayerID()
local hostID = playerList.getHostPlayerID()
local players = playerList.getPlayerList()

if playerID and playerList.isHost(playerID) then
    -- host-only lobby logic
end

if playerList.allPlayersReady() then
    -- still check resources.allTransfersDone() and networkMods.allModsSynchronized()
end
```

These calls and return types follow the PlayerList source above; this snippet was not run against a live lobby in this pass.

## Pitfalls and review checks

- `playerID` is not an entity id. `lookUpByPeerID`/`PEER_ID` exist because the transport also has peer ids.
- `getPlayerList()` is filtered to the local room; use `getCrossRoomPlayerList()` if you really need every player.
- `setAttribute` is a no-op when disconnected and otherwise sends a reliable message; reading the value back immediately may still show the old state.
- `localPlayerID` and `hostPlayerID` are cleared on disconnect. Guard nil before comparing ids.
- `allPlayersReady()` is cached and considers spectators ready; it is not the only start condition (`CharacterSelector.lua:291-293`).
- PlayerList is client-side; server-side code has `necro.server.ServerPlayerList`. Do not read single-player-only state when a remote client is connected.
- Do not write private or server-owned `PlayerAttribute` keys; lobby UI is not a gameplay channel.

## Open questions

- Exact value types accepted by `setAttribute` (number vs string vs table) and server-side validation were not read in this pass; check the Netplay enum page and `ServerPlayerList` before storing structured data.
- The full `PlayerAttribute` numeric list above comes from the manual's enum table; only part of the source metadata was inspected.
- No real multiplayer lobby or connection test was performed for this research pass.

## Official-mod examples (v0.14.0 — static source review only)

- **RC is not a multiplayer implementation.** The talk describes state replication, lockstep, rollback, sparse turnID buffers and local beat authority, but the mod is a local scripted presentation. Do not present those claims as verified Synchrony APIs. [RC study](../../official-mod-studies/rc.md)
- **HyperRando parity is inferred.** It adds no net/replay code; its seed relies on the stock shared-settings sync path. No multiplayer run was performed. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `modules/necro.client.PlayerList/`, `SinglePlayer/`, `necro.network.Netplay/` (`PlayerAttribute`), `events/lobby/`, the `MultiplayerMenu` page; `necro.server.ServerPlayerList` exists.
- Lua: `scripts/necro/client/PlayerList.lua:21-173,194-275`; `scripts/necro/client/CharacterSelector.lua:276-293,1128-1141`; `scripts/necro/network/Netplay.lua:60-132`; `scripts/necro/debug/DebugEval.lua:16-32`.

Related: [Networking](networking.md) · [Synchronization](synchronization.md) · [Multi-room servers](multi-room-servers.md) · [Topic index](../../topic-index.md)
