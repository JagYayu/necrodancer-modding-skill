---
topic: spectating
title: Spectating
group: game-mechanics
coverage: covered
---
# Spectating

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The local spectator state machine: the `Spectator` API, the stored per-player spectating state, the local `isActive` focus mode, target switching, late joiner handling, the `objectSpectate` / `objectUnspectate` events, and how spectating changes focus, perspective and segment visibility. Related: [Perspective](../game-mechanics/perspective.md), [Segments](../game-mechanics/segments.md), [Multiplayer](../technical-concepts/multiplayer.md), [Level completion](../game-mechanics/level-completion.md).

## Verified notes

- **API (docs).** `necro.game.character.Spectator` exposes `setSpectating(playerID, spectating)`, `isSpectating(playerID)`, `getPlayerSpectatorState(playerID): boolean|nil`, `getNextSpawnablePlayerID()`, `isLateJoinCharacterSelectable()`, `join(playerID)`, `toggle(playerID)`, `isActive()`, `setTargetPlayerID(playerID)`, `getTargetPlayerID()`, `getAvailableTargetPlayerIDs()`, `nextPlayer()` and `previousPlayer()` (docs: `modules/necro.game.character.Spectator/`). The docs describe `getPlayerSpectatorState` as a deliberate tri-state: true for a disconnected, reconnected-but-not-yet-unspectated, or manually selected spectator; false for a participating player (including dead or descended, waiting to respawn); nil for a player who never selected a character. The doc adds that reading it is safe from gameplay code and cannot desync, and explicitly says a disconnection is intentionally indistinguishable from manual spectating.
- **Where the state lives (source).** The per-player state is a run snapshot variable, `spectators = snapshot.runVariable({})`; `target = nil` and the local `active` flag are module locals (`scripts/necro/game/character/Spectator.lua:62-65`). Before `gameStateReset`, `resetSpectators` sets `spectators[playerID] = false` for every valid initial character (`335-341`). `isPlayerSpectating(playerID)` returns `spectators[playerID] ~= false` while in game and otherwise reads the netplay attribute `PlayerAttribute.SPECTATING` (`87-93`); the exported `isSpectating` calls it (`155-157`). In contrast, `getPlayerSpectatorState` returns the raw `spectators[playerID]` value (`159-161`) — hence `nil` can still appear there. `getSpectatorTableEntry` treating `nil` as true means `isSpectating` and the raw tri-state are not interchangeable when the table entry is unset.
- **Changing the state is an action, not a table write (source).** `setSpectating` only works for local players; with a nil `playerID` it loops all local player IDs (`Spectator.lua:145-153`). `changeLocalPlayerSpectatingState` rejects non-local players and sequence-sync replay, compares the current state, checks DLC ownership when joining, then in game queues `action.System.SPECTATE` / `UNSPECTATE` through `clientActionBuffer`, or calls `characterSelector.setSpectating` in the lobby (`117-143`). Those actions are applied in the `event.turn` handler at `379-384`; `SPAWN_PLAYER_CHARACTER` and `ASCEND` also set the stored state to false via `spectatorActionAttributes` (`343-358`). If a non-spectating player is on a descent-allow-ascent tile, `setSpectating(playerID, false)` queues `ASCEND` instead (`140-142`). The lobby path also writes the `SPECTATING` attribute (`139`).
- **Local camera state (source).** `isActive()` returns the module-local `active` (`224-226`). It is recomputed each tick by `updateSpectatorModeFlag`: active = in game and `allLocalPlayersDeadOrSpectating()`; `allLocalPlayersDeadOrSpectating` ignores invalid targets unless instant replay or a pending run summary is active (`269-290`). On a change it calls `focus.update()` and `perspective.update()`. Input while active uses menu-left/right or directional left/right to change target, and select/bomb to `join`; when inactive, `SELECT` can join only when a spawnable player exists (`292-308`). `checkTargetValidity` moves the target when it becomes invalid (`310-316`). `Spectator` also listens to `event.tick` to update the spawnable-player ID, mode flag, input, target validity and visual updates (`318-334`).
- **Transitions are events (docs + source).** `events/object/#event-objectSpectate` documents `playerID` and a boolean `suppressed` (“the player is not allowed to begin spectating”), with handler orders `checkDescent`, `player`, `spectator`, `intangible`, `descent`; it fires when a player starts spectating, excluding auto-spectate on death. `event.objectUnspectate` mirrors it with `suppressed` (“not allowed to join the game”) and the order `checkDescent`, `ascent`, `player`, `participation`, `spectator`, `descent`, `rhythmLeniency`, `tangible`, `move`. Source: when not suppressed, `objectSpectate` sets `spectators[playerID] = true`, sets `entity.spectator.active = true`, refreshes tangibility for `spectatorIntangible` entities and handles descent (`Spectator.lua:394-416`); `objectUnspectate` sets false, clears `spectator.active`, updates visibility/tangibility and can move a joining player to a vacant tile via `spectatorMoveToVacantTileOnJoin` (`417-457`). The entity components are `spectator` (`active` false), `spectatorIntangible` and `spectatorMoveToVacantTileOnJoin` (`mask` default `collision.Group.PLAYER_PLACEMENT`, `moveType` 0) (`SpectatorComponents` docs).
- **Focus, perspective and segment visibility (source).** `event.updateFocusedEntities`'s `addSpectatorTargets` handler is where the spectator view is chosen: with a target it focuses that player's entity and sets `focusable.flags = focus.Type.SPECTATE_SINGLE`; without one it selects all non-spectating player entities, gives them `SPECTATE_MULTIPLE` and sets `ev.intangibleFlags = 0` (`Spectator.lua:494-518`). A spectating entity suspends personal rhythm judgment via `objectUpdateRhythm` (`458-465`); descent completion enables `spectator.active` for `descentSpectateOnCompletion` entities and arrival restores the stored value (`466-477`). The spectator camera setting `camera.segmentVisibility.spectator` (default `MAIN_FLOOR`) is the one used while `Spectator.isActive()` (see [Segments](../game-mechanics/segments.md); `scripts/necro/game/vision/SegmentVisibility.lua:73-84`).
- **Late joiners (source).** `isLateJoinCharacterSelectable` delegates to the configured character-select mode function and excludes the level editor and a `lateJoinCharacterOverride` (`Spectator.lua:167-171`). `lateJoinAsCharacter` requires DLC ownership, queues `action.System.SPAWN_PLAYER_CHARACTER` with the chosen character, and sets `CHARACTER` then `SPECTATING=false` attributes (`173-181`). `getNextSpawnablePlayerID` is updated each tick, only when late join is enabled, not in replay, not in the editor, and a local player has no spawned character (`255-267`). A new local co-op player is auto-joined by `localCoopPlayerAdded` (`478-482`). `gameStateLevel` also checks DLC ownership and auto-spectates unowned characters (`519-531`).
- **Leaderboard data.** The leaderboard context keeps a maximum `spectatorCount` (`Spectator.lua:483-493`) — useful when you tag a run and must not count spectators as players. `Spectator.isActive()` is a local camera condition, not “this player is globally a spectator”.
- **Wiki flow (wiki-only).** `Multiplayer` → Online Co-Op says dead players enter Spectator Mode and can switch between living players' perspectives until all living players descend (then the dead revive) or everyone dies; a player who voluntarily entered spectator mode without dying that floor can return at any time, even when everyone else is dead. The same page says online players have their own perspective without sharing views, items or gold. `Menu` documents the auto-spectate-idle-players setting. Wiki is used for the intended flow only; the API semantics above are from docs/source.

## How to do it

1. Read state with the right question. `Spectator.isActive()` answers “is the local camera in spectator mode?”; `isSpectating(playerID)` answers the stored per-player state; `getPlayerSpectatorState(playerID)` gives the docs' tri-state (nil included). For HUD labels use `getTargetPlayerID()` and `getAvailableTargetPlayerIDs()` after confirming `isActive()`.
2. Request a transition by calling `Spectator.setSpectating(playerID, true)` or `Spectator.setSpectating(nil, false)` from a local-player context. While a session is in game the request is queued as `action.System.SPECTATE` / `UNSPECTATE` for the next turn (`Spectator.lua:117-143,343-384`); do not assign `spectators[playerID]` or `entity.spectator.active` yourself. `Spectator.join` / `toggle` wrap that call for join behavior.
3. Switch targets with `setTargetPlayerID(id)` (or `nextPlayer` / `previousPlayer`, which skip invalid targets via the available list). The focused entity and its perspective update through `updateFocusedEntities`; related systems ([Perspective](../game-mechanics/perspective.md)) get recomputed. Changing target is local and does not need a turn action.
4. To veto or annotate a transition, register a handler on `event.objectSpectate` / `event.objectUnspectate` and set `ev.suppressed = true` before the engine orders that act on the state. The docs list valid order slots (`checkDescent`, `player`, `spectator`, `intangible`, `descent` for spectate). Avoid handling `player` if you need to read an already-updated state, and remember the docs say this event excludes auto-spectate on death.
5. For late-join UI or tooling, check `isLateJoinCharacterSelectable()` and optionally the next spawnable ID; `join` handles the character selector path in game. Do not assume a spectator has a player entity with `spectator.active`.

## Minimal example

```lua
local Spectator = require "necro.game.character.Spectator"

-- Source-inferred (not run in-game): veto spectating for a tagged player.
event.objectSpectate.add("myModBlockSpectate", {order = "checkDescent"}, function(ev)
    if myModIsBannedPlayer(ev.playerID) then   -- your condition
        ev.suppressed = true
    end
end)

-- Read-only example for a HUD poll.
if Spectator.isActive() then
    local target = Spectator.getTargetPlayerID()
    local candidates = Spectator.getAvailableTargetPlayerIDs()
end
```

## Pitfalls and review checks

- `getPlayerSpectatorState` distinguishes nil from false; `isSpectating` treats a missing table entry as true in game because of `~= false` (`Spectator.lua:71-93`). Pick the contract that matches your question and do not use boolean negation across both.
- Disconnections are indistinguishable from manual spectating (docs). Never use the state for penalties or to infer intent. `getPlayerSpectatorState` docs also says it is safe and does not desync.
- `isActive()` is a module-local camera flag updated by `event.tick` after checking all local players, not a replicated per-player field; it can briefly lag a state change delivered by the turn action. Resolve the transition and then read it after the turn.
- A spectator is not necessarily an entity: dead/descended players have a player entity that becomes intangible; `spectator.active`, `getPlayerSpectatorState` and `isActive` can disagree by design. Do not gate entity logic on `spectator` alone.
- `objectSpectate` is documented as excluding auto-spectate on death; a death-triggered spectator will not appear in that event. Use `updateFocusedEntities` / `getPlayerSpectatorState` polling for those cases.
- Do not call `setSpectating` every tick: `changeLocalPlayerSpectatingState` checks the current state and queues a turn action only on a change (`117-143`); a same-turn flood of actions is still wasted work.
- Auto-join of a new local player happens in `localCoopPlayerAdded`; tests with local co-op plus late join should expect that path (`478-482`).
- The `SpectatorHUD` module exists but was not read for this page; do not infer its controls or layout from this topic.

## Open questions

- No game run was performed. The statements are docs-declared or source-reviewed; input mappings came from source only.
- `getPlayerSpectatorState`'s nil meaning (“never selected a character”) versus a bare unset table entry was not exercised; the source simply returns `spectators[playerID]`.
- `Spectator.isActive()`'s behaviour during instant replay/run summary was read only in `allLocalPlayersDeadOrSpectating` (`269-279`); it was not tested.
- The full DLC-ownership auto-spectate path and character-selector UI were not traced beyond the snippets listed.
- Wiki pages used for the player-facing flow only; their co-op wording is not an API contract.

## Sources read

- Docs: `modules/necro.game.character.Spectator/`; `events/object/#event-objectSpectate`; `events/object/#event-objectUnspectate`; `SpectatorComponents` (`spectator`, `spectatorIntangible`, `spectatorMoveToVacantTileOnJoin`).
- Lua: `scripts/necro/game/character/Spectator.lua:62-186,186-385,386-525` (state, actions, event handlers, focus and late join); `scripts/necro/game/vision/SegmentVisibility.lua:73-84`.
- Wiki: `Multiplayer` (Online Co-Op), `Menu` (wiki-only flow/context).
- Related: [Perspective](../game-mechanics/perspective.md), [Segments](../game-mechanics/segments.md), [Multiplayer](../technical-concepts/multiplayer.md), [Level completion](../game-mechanics/level-completion.md), [Topic index](../../topic-index.md).
