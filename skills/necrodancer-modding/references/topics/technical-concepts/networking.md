---
topic: networking
title: Networking
group: technical-concepts
coverage: covered
---

# Networking

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Low-level netplay vocabulary: `Netplay` enums and helpers, message dispatch and send wrappers, and the rules for extending protocol enums. Use this to read the protocol or add a small custom message; most gameplay mods should use events and [Actions](actions.md) instead.

## Verified notes

- **Manual surface.** `docs: modules/necro.network.Netplay/` defines `MessageType`, `GameState`, `Resource`, `SocketType`, `Channel`, `PlayerAttribute`, `RoomAttribute`, `ServerAttribute` and the helper functions below. `scripts/necro/network/Netplay.lua` is 316 lines.
- **Message types (docs + source).** Built-ins 1–29: `LOGIN=1`, `CLOCK_SYNC=2`, `PLAYER_ATTRIBUTE=3`, `PLAYER_ATTRIBUTE_LIST=4`, `CHAT=5`, `GAME_STATE=6`, `PLAYER_INPUT=7`, `DISCONNECT=8`, `LATENCY_LIST=9`, `RESOURCE=10`, `SEQUENCE_SYNC=11`, `SNAPSHOT_BROADCAST=12`, `SNAPSHOT_REQUEST=13`, `SNAPSHOT_RESPONSE=14`, `HOST_CHANGE=15`, `ROOM_CHANGE=16`, `FAST_FORWARD=17`, `LOCAL_COOP_ADD_PLAYER=18`, `LOCAL_COOP_REMOVE_PLAYER=19`, `LOCAL_COOP_PLAYER_INPUT=20`, `LOCAL_COOP_PLAYER_ATTRIBUTE=21`, `ROOM_ATTRIBUTE=22`, `INPUT_UNLOCK_REQUEST=23`, `LEVEL_COMPLETION_HINT=24`, `SERVER_ATTRIBUTE=25`, `RESOURCE_LOG_RESET=26`, `PING_TOOL=27`, `PASSWORD_PROMPT=28`, `BADGE_OVERRIDE=29`. The manual also shows mod extension keys such as `NecroEdit_Undo`. `Netplay.lua:12-59` declares `MessageType enum.protocol`, `GameState {UNINITIALIZED=0, LOBBY=1, IN_GAME=2}`, and `Resource {DUNGEON=1, GAME_SETTINGS=2 (requireResync), MOD_LIST=3 (requireResync), RNG_SEED=4, REPLAY=5, PROGRESSION=6}`.
- **Other enums and limits.** `Netplay.lua:178-216`: `Channel {NONE=0, GAME=1, CHAT=2, RESOURCES=1}` (the source notes `RESOURCES` shares the value of `GAME` to work around ordering when joining rooms). `SocketType`: `LOCAL=0` (prefix `l`), `UDP=1` (`u`), `STEAM=2` (`s`), `STEAM_MULTI=3` (`m`), `GALAXY=4` (`g`), `TCP=5` (`t`), `BRAINCLOUD=6` (`b`). Constants: `DEFAULT_PORT=10801`, `DEFAULT_MAX_PLAYERS=4`, `LOBBY_TITLE_MAX_LENGTH=40`, `USERNAME_MAX_LENGTH=32`, `CHAT_MESSAGE_MAX_LENGTH=256`, `STATE_CHANGE_COOLDOWN` 50 ms, `STATE_CHANGE_MAX_COUNTDOWN` 10 s, `LATENCY_UPDATE_INTERVAL` 1 s.
- **Room and server attributes.** `RoomAttribute` (`Netplay.lua:133-147`): `TEMPO_MULTIPLIER=1`, `CHECKSUM=2`, `PLAYER_LIST_RETENTION=3`, `CUTSCENE=4`, `READ_ONLY_SETTINGS=5`, `INPUT_LOCK_THRESHOLD=6` (private), `REPLAY_RESOURCE_INDEX=7`, `LEVEL_SEQUENCE=8`, `RUN_SUMMARY_SYNC=9`, `INITIAL_VERSION=10`, `RESUME_COUNT=11`. `ServerAttribute` (148-177): `NAME=1`, `VERSION=2`, `MAX_PLAYERS=3` (sync), `MODS=4`, `TIMER=5`, `LEVEL=6`, `MODE=7`, `CHARACTERS=8`, `PING_LOCATION=9`, `PLAYERS=10` (sync), `PLATFORM=11`, `LEVEL_COLOR=12`, `LOBBY_VISIBILITY=13` (sync), `SESSION_UNIQUE_ID=14` (sync), `PLATFORM_LOCK=15` (sync), `PASSWORD=16`, `REGION_ID=17`, `REGION_LATENCY=18`.
- **Extending protocol enums is load-time only.** `scripts/system/utils/Enum.lua:171-173`: `extend(key, value)` calls `scriptMetaInfo.prefixWithNamespace(key)`; lines 346-359 show the protocol transformer returns the key (a string) for non-built-in values; line 181 raises `Attempt to modify enumeration (use Enum.extend() at load-time to register additional enumerators)` on direct writes. So an extended message type is a namespaced string, not a number: register it at load time and keep the returned value; never hard-code extension ids.
- **Helpers, from `Netplay.lua:217-314`.** `getMessage(ev)` returns `ev.message[1], ev.message[2]` only when `ev.type == network.EventType.MESSAGE_RECEIVED` and `ev.message` is a table, else nil. `makeMessage(messageType, messageData)` returns `{messageType, messageData}`. `isPartialResourceUpdate(message)` is true when `message.path` is a table and `#message.path ~= 0`. `applyResourceUpdate(targetResource, message)` sets name/version, deserialises `message.data`, and for a partial update writes through `utils.setKeyAtPath(targetResource.data, message.path, data)` (with warnings for failure or missing data); otherwise it assigns the data. `splitVersion(version)` returns four numbers `major, minor, patch, build` (invalid → zeros; build may be prefixed by `-` or `.`, with an optional letter). `isVersionCompatible(versionRemote, versionLocal)` returns **two values**: `true, nil` when equal; `false, remoteIsOlder` when major/minor/patch differ; `true, remoteIsOlder` when only build differs; else `true, nil`. `versionLocal` defaults to the session version. `isEarlyAccessVersion(version)` is `splitVersion(version) == 3`.
- **Message delivery (`scripts/necro/client/ClientEvents.lua:165-166,180-192`).** `event.clientMessage` is an enum selector over `netplay.MessageType`. `receiveMessage` ignores an unregistered message type after `log.debug("Ignoring network message with type %s", ...)`; for a player-targeted (P2P) message it fires `clientMessageP2PSelector.fire({message, type=messageType, playerID}, messageType)`, otherwise `clientMessageSelector.fire(message, messageType)`. The ordinary handler therefore receives the message payload array as its argument, not a wrapper table keyed by `message`.
- **Sending (`scripts/necro/client/GameClient.lua:336-370`).** `sendReliable(messageType, message, channel?)` calls `netClient.sendReliable(netplay.makeMessage(messageType, message), channel or netplay.Channel.GAME)`; with no network client it logs `Attempt to send data without an active network connection`. `sendUnreliable` is 336-342; `broadcast` (352-356) is only available when peer-to-peer broadcast is enabled and a client broadcast function exists; `sendTransfer` is 364-370. Register the receive handler before relying on a reply.
- **Design context.** `docs: overview/#networking-and-synchronization` describes local play with speculative outcomes: local actions are processed immediately and reconciled later, which is why simulation code must be deterministic (see `#determinism`). The 680-page manual also carries low-level modules such as `system.network.Client/`, `Server/`, `Common/`, `HTTP/`, `IPC/`, `LocalProxy/`, `LocalTunnel/`, `ReliableHandler/`, `ReliablePassthrough/` and `necro.network.ActionBuffer/`; several pages explicitly say “internal API, not available for use in mods” (for example `necro.mod.NetworkMods/`). Check each page's Info line before calling anything there.

## How to do it

1. Read the `docs: modules/necro.network.Netplay/` page and the specific receiver you intend to use; confirm the page is not marked internal.
2. To add a message type, extend the protocol enum at load time (the returned namespaced value is what you send and pass as the `event.clientMessage` handler key). Extension entries are strings; do not compare them to numeric ids.
3. Send with the client helper (`GameClient.sendReliable(messageType, payload)`, optionally a channel) after confirming a connection exists. Validate the payload shape in the receive handler before mutating any state.
4. For resource/version logic use `Netplay.splitVersion`, `Netplay.isVersionCompatible` (two return values) and `Netplay.isEarlyAccessVersion`; do not string-compare version text.
5. For multiplayer gameplay, start from [Synchronization](synchronization.md): most bugs are determinism bugs, not transport bugs.

## Minimal example

```lua
local netplay = require("necro.network.Netplay")

local major, minor, patch, build = netplay.splitVersion("4.2.1-b5713")
local compatible, remoteIsOlder = netplay.isVersionCompatible("4.2.1-b5713", "4.2.1-b5713")

if not compatible then
    -- refuse to join / start
end
```

The helpers and their two-value return are source-reviewed at `Netplay.lua:253-310`; this snippet was not exercised in a live connection.

## Pitfalls and review checks

- `isVersionCompatible` returns a second boolean-or-nil value; capture only the first if you do not need it, and do not treat the second as an error.
- Extended `MessageType` values are namespaced strings. Calling `Enum.extend` after load time raises `Attempt to modify enumeration (use Enum.extend() at load-time to register additional enumerators)` (`Enum.lua:181`).
- `getMessage(ev)` only meaningful for `network.EventType.MESSAGE_RECEIVED` events; check the event type or read the payload directly in a `clientMessage` handler.
- An unregistered message type is silently ignored apart from a debug log (`ClientEvents.lua:180-192`), so a missing `event.clientMessage` registration looks like a lost packet.
- `applyResourceUpdate` for partial updates expects existing data and a `message.path` table; do not use it on arbitrary payloads.
- Numeric `MessageType` ids and `Channel.RESOURCES == GAME` are implementation details; use enum names and the returned extended values.
- Do not assume chat/HTTP or general network access exists for mods; this layer is the game's netplay protocol.

## Open questions

- Transport implementations, ordering and reliability semantics were not read beyond the send wrappers and selector dispatch cited above.
- A two-client custom message exchange was not run during this research pass.
- Some helper descriptions in the generated manual are terse; argument contracts here follow the source line ranges above.

## Official-mod examples (v0.14.0 — static source review only)

- **Cosmetic unreliable broadcast (Drift).** Extends the netplay message enum, sends `{x,y,vx,vy,r,globalTime,levelUniqueID,skd}` with `GameClient.sendUnreliable`, relays via `event.serverMessage`/`ServerSocket.sendUnreliable` to the room except the sender, and accepts only matching `CurrentLevel.getUniqueID()` plus a newer per-sender clock. No ack/resend/validation; this is not gameplay authority. [Drift study](../../official-mod-studies/drift.md)
- **RC has no netcode.** Its “Server/Client” figures are decorative shrines; its networking history is talk narration only. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.network.Netplay/`; the index-listed `system.network.*` and `necro.network.*` pages (Info-line check only for the internal examples); `overview/#networking-and-synchronization`, `#determinism`.
- Lua: `scripts/necro/network/Netplay.lua:12-59,133-216,217-314`; `scripts/system/utils/Enum.lua:171-181,346-359`; `scripts/necro/client/ClientEvents.lua:165-166,180-192`; `scripts/necro/client/GameClient.lua:336-370`.

Related: [Multiplayer](multiplayer.md) · [Synchronization](synchronization.md) · [Fast forward](fast-forward.md) · [Topic index](../../topic-index.md)
