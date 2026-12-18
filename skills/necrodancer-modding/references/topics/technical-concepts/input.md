---
topic: input
title: Input
group: technical-concepts
coverage: covered
---

# Input

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The client input path from local key/touch input to an action in the action buffer: blocking predicates, the beatmap/turn pipeline, input buffering at level starts, and the per-player input lock. Use this when adding controls or reading raw input in UI/gameplay code. For definitions of the actions themselves see [Actions](actions.md) and [Beatmap](beatmap.md).

## Verified notes

- **Manual surface (`docs: modules/necro.client.Input/`).** `AutoMoveMode`: `NEVER=0`, `ANY_TEMPO=1`, `DOUBLE_TEMPO=2`, `QUADRUPLE_TEMPO=3`. Functions: `add(actionID, playerID, args)` (“Inputs an action on behalf of the specified local player”), `isBlocked()`, `isPlayerInputBlocked()`, `isAutoPauseActive()`, `updatePlatformInputContext()` and `getTimeSinceInputProcessing()`. `docs: modules/necro.client.input.InputBuffer/` exposes flags `GENERIC=1`, `INTRO=2`, `RUN_START=4`, `LEVEL_TRANSITION=8` and `activate(flag, timeout)`, `deactivate(flag)`, `isActive()`, `actOnLevelStart(actionID, playerID)`. `docs: modules/necro.client.InputLock/` has `isActive(playerID)`, `hasQueuedInputs(playerID)` and `isValidPeerToPeerTurnID(turnID)`; a server-side `necro.server.ServerInputLock/` page exists.
- **`Input.add` (source-reviewed, `scripts/necro/client/Input.lua:242-256`).** `playerID` defaults to `playerList.getLocalPlayerID()`. It builds `ev = {beatmap=beatmap.get(playerID), playerID=playerID, action=actionID, args=args, flags=ability.getActionFlags(actionID)}`, fires the client `addInput` event, and returns `ev.success`.
- **Blocking predicates (`Input.lua:258-268`).** `isBlocked()` is `chat.isChatboxOpen() or menu.isOpen() or characterSelector.isOpen()`—the manual notes overdue beats are still processed in this state. `isPlayerInputBlocked()` additionally checks pause, sequence sync, fast-forward, spectator, cutscene, input lock, instant replay and blocking beat countdown. `isAutoPauseActive()` is `currentLevel.getMode().autoPause ~= false and ((autoPause or tempAutoPause) and not spectator.isActive() or singlePlayer.isActive())`. They answer different questions: use the right one for your gate.
- **The `addInput` pipeline (handlers observed in `Input.lua`).** Order keys: `ignoreAction` (148-152: an action flagged `ability.Flag.IGNORE_ACTION` is suppressed), `beatmap` (158-190: assigns `ev.time`/marks a missed beat using the beatmap, rhythm bypass and lockout rules; `missedBeat` at 191-218 replaces the action with `Action.System.MISSED_BEAT`), `turnID` (`computeEffectiveTurnID`, 219-231: `turnID = max(turn.getTurnIDForTime(ev.time), 1)`, then `clientActionBuffer.findAvailableTurnID(ev.playerID, turnID, turnBumpLimit)`; it computes `ev.timeOffset = ev.beatmap.getCalibratedMusicTime() - turn.getTurnTimestamp(ev.turnID)` or logs `Could not perform player action: next %s turn IDs already occupied`), and `actionBuffer` (232-240: `clientActionBuffer.addAction(ev.playerID, ev.turnID, ev.action, timeOffsetMs, ev.args)` and sets `ev.success=true`).
- **Per-player beatmap and input context (`Input.lua:312-359`).** `getPlatformInputContext()` returns the menu/key-rebinder context when a menu is open, `controls.Context.EDITOR` when `currentLevel.getMode().isLevelEditor`, `controls.Context.REPLAY` when spectating, otherwise `IN_GAME`. `updatePlatformInputContext()` clears the cached context. `getTimeSinceInputProcessing()` returns whether input was ever processed and the elapsed time since, in seconds.
- **Input buffering (`scripts/necro/client/input/InputBuffer.lua`, 108 lines).** The `Flag` constants are `enum.bitmask` entries encoded as bit positions (`InputBuffer.lua:21-26`); the runtime values equal the docs (`GENERIC=1`, `INTRO=2`, `RUN_START=4`, `LEVEL_TRANSITION=8`) because the enum shifts `1 << (value-1)`. `inputBufferingEnabled` is user setting `input.buffering.enabled` (default true): “If a button is pressed during a level transition, it will be carried over to the next level.” `activate(flag, timeout)` is a no-op when buffering is disabled, the flag is zero or a cutscene is active (42-53); on the first flag it enables the multi-key combo input buffer and schedules auto-deactivation (default timeout 5 s, 36-40), then ORs the flag. `deactivate(flag)` unmasks it and disables the buffer when zero (55-62); `isActive()` reads `multiKeyCombo.isInputBufferEnabled()` (64-66). Flags clear on `gameStateLevel`, `cutsceneBegin` and error (68-76). `actOnLevelStart(actionID, playerID)` (84-89) schedules `gameInput.add(actionID, playerID)` for the next level start only if `clientActionBuffer.getLatestTurnID(playerID) == nil`; defaults are `Action.Special.IDLE` and the local player (78-82). `idleOnLevelStart` (91-106) uses it for local tangible entities on regular floors.
- **Input lock (`scripts/necro/client/InputLock.lua`).** Settings (24-54): `rollback.inputLock.queueSize` default 5 (stale rejected inputs retried at most this many), `networkSilenceDelay` 5 s, `turnTolerance` 3 s, `updateInterval` 1 s, `peerToPeerTolerance` 3 s. `isActive(playerID)` (70-76) is the local flag for the local player, otherwise reads `playerList.getAttribute(playerID, netplay.PlayerAttribute.INPUT_LOCKED)`. `hasQueuedInputs(playerID)` (78-80) checks the rejected-input queue. `isValidPeerToPeerTurnID(turnID)` (86-88) accepts nil or a turn at/after `getThresholdTurnID(peerToPeerTolerance)` (82-84, derived from `music.getMusicTime()` minus the tolerance). A `lobbyCooldown` handler is registered on client `addInput` (117+).
- **Raw input level (`docs: system.game.Input/`, 39 headings).** `keyDown(keyname)`, `keyPress(keyname)` (“Checks if the key with the specified name was just pressed”), `keyRelease(keyname)`, `suppressKey(keyname)` (prevents the keypress being recognized in the same frame), `isKeySuppressed`, `getPressedKeys()` (keys pressed in the current frame), `getHeldKeys()`, mouse helpers (`mouseDown`, `mousePress`, `mouseRelease`, `mouseX`, `mouseY`, `scrollX`, `scrollY`, `mouseFocus`), touch helpers (`touch(): Input.Touch[]`, `touchID(id)`, `touchPress(): Input.Touch?`), `text()`, `rawEvents()`, `lookUpRawKey(keyID)`, `getRawKeyID(keyName)`, `anyKeyPressed()`, controller helpers (`getControllerInfo`, `isControllerConnected`, `isLegacyControllerEnabled`, `vibrate(controllerID, intensityLow, intensityHigh, duration)`), text entry (`beginTextEntry`, `pollTextEntryResult`, `finishTextEntry`, `isOnScreenKeyboardVisible`) and frame/replay helpers (`getFrameIndex`, `appendKeyEvents`). `Input.Touch` and `Input.ControllerType` classes exist. This is the polling layer, not the action system.
- **Rhythm boundary.** `docs: overview/#rhythm` states the beatmap is client-side; the client turns a local input into a directional action or `MISSED_BEAT`. Do not use a local beatmap timestamp to decide an in-turn gameplay outcome; see [Beatmap](beatmap.md).

## How to do it

1. For custom controls, prefer `necro.game.data.CustomActions` (see [Actions](actions.md)) over raw polling or `Input.add`.
2. If you call `Input.add`, pass an `Action` enum and the actual local playerID; check `Input.isBlocked()`/`isPlayerInputBlocked()` first, and respect the resulting `ev.success` rather than assuming dispatch.
3. Read raw keys (`system.game.Input`) only in UI or where the action pipeline cannot express your control. `keyPress` is edge-triggered; use `keyDown`/`getHeldKeys` for held state.
4. For a level-transition action use the `InputBuffer` API (`activate(flag, timeout)` plus `actOnLevelStart`) rather than inventing your own buffering.
5. Check `inputLock.isActive(playerID)` where you need the per-player lock state; keep input handling client-local and never send raw key state to peers.

## Minimal example

```lua
local input = require("necro.client.Input")
local action = require("necro.game.system.Action")
local playerList = require("necro.client.PlayerList")

local playerID = playerList.getLocalPlayerID()
if playerID and not input.isBlocked() and not input.isPlayerInputBlocked() then
    local ok = input.add(action.Direction.RIGHT, playerID, nil)
    -- ok is ev.success from the addInput pipeline
end
```

The call contract follows `Input.lua:242-256`; this snippet was not executed in the game in this pass.

## Pitfalls and review checks

- `isBlocked()` and `isPlayerInputBlocked()` are different: the first is essentially “a menu/chat has focus”; the second also covers pause, spectator, cutscene, locks and sequence sync.
- `Input.add` only acts for a local player and returns a success flag; it goes through the beatmap/turn pipeline, so calling it repeatedly or outside a sensible turn can enqueue surprising actions.
- `keyPress` is an edge trigger for the current frame; sustained input must read `keyDown`/`getHeldKeys`.
- Do not hard-code InputBuffer flag numbers; use the named flags. Their definitions are bit positions fed through `enum.bitmask`.
- Input lock is per-player: a locally locked player is not the same as a globally blocked game.
- Raw input is client-local; never use it in a shared gameplay calculation or send it as a substitute for actions.

## Open questions

- The low-level PlatformInput layer was not read; only the documented `system.game.Input` helpers were enumerated.
- Step-level arguments for some `system.game.Input` functions (for example controller ids and `beginTextEntry`) were not inspected beyond the docs signatures.
- No custom input mapping or buffer flow was tested live in this pass.

## Official-mod examples (v0.14.0 — static source review only)

- **Surgical input-time rewrite (Drift).** `clientAddInput` at order `beatmap` seq 1 sets `ev.time=ev.beatmap.getCalibratedMusicTime()` only for car Drift actions/special actions; `objectCheckAbility` strips beat/ability bits and `objectUpdateRhythm.autoPlay=true`/HUD flags complete the opt-out. [Drift study](../../official-mod-studies/drift.md)
- **Consuming menu keys (RC).** Tick order `input` checks `not gameInput.isBlocked()`, uses `controls.consumeMiscKey(Misc.MENU_LEFT/RIGHT/SELECT)` and `controls.consumeActionKey(action.Special.BOMB)`, and raw `input.keyPress('PageUp/PageDown')` followed by `input.suppressKey(...)`. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.client.Input/`, `modules/necro.client.input.InputBuffer/`, `modules/necro.client.InputLock/`, `system.game.Input/`, `overview/#rhythm`; `modules/necro.server.ServerInputLock/` exists.
- Lua: `scripts/necro/client/Input.lua:148-268,312-359`; `scripts/necro/client/input/InputBuffer.lua:18-108`; `scripts/necro/client/InputLock.lua:24-88,117+`; `scripts/system/utils/Enum.lua:285-295`.

Related: [Actions](actions.md) · [Beatmap](beatmap.md) · [Timing](timing.md) · [Topic index](../../topic-index.md)
