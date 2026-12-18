---
topic: actions
title: Actions
group: technical-concepts
coverage: covered
---

# Actions

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The action vocabulary (directions, special actions, system actions, result codes), the client action packet and buffer, and how to register custom actions and hotkeys. Use this when handling player intent, defining abilities or interpreting turn events. Related: [Input](input.md), [Beatmap](beatmap.md), [Timing](timing.md).

## Verified notes

- **Direction and rotation (docs + `scripts/necro/game/system/Action.lua:8-28`).** `Direction`: `NONE=0`, `RIGHT=1`, `UP_RIGHT=2`, `UP=3`, `UP_LEFT=4`, `LEFT=5`, `DOWN_LEFT=6`, `DOWN=7`, `DOWN_RIGHT=8`. `Rotation`: `IDENTITY=1`, `CCW_45=2`, `CCW_90=3`, `CCW_135=4`, `MIRROR=5`, `CW_135=6`, `CW_90=7`, `CW_45=8`.
- **Special actions.** Source base values (`Action.lua:29-37`): `IDLE=0`, `ITEM_1=9`, `ITEM_2=10`, `BOMB=11`, `THROW=12`, `SPELL_1=13`, `SPELL_2=14`. The manual then lists runtime extensions: `PING_NEARBY=15`, `CharacterSkins_CharSkins_update=16`, `NecroEdit_Cmd=17`, `NecroEdit_CmdP=18`, `ManualUnlock=19`, `EnsembleChooseCharacter=20`, `CoopSoulLink=21`, `LobbyResetPos=22`, `TriggerFadeout=23`, `TriggerChangeCharacter=24`, `TriggerConfirm=25`. Example registrations: `scripts/necro/client/Ping.lua:706-730` calls `customActions.registerHotkey` with ids `PING_CURSOR` (`context=IN_GAME`, keyBinding `Mouse_1`/`{}`) and `PING_NEARBY` (`perPlayerBinding=true`, `context=controls.Context.IN_GAME`). Extended Special values are namespaced strings.
- **System actions (docs).** `SPECTATE=-1` (makes the player entity intangible and spectates), `UNSPECTATE=-2`, `SPAWN_PLAYER_CHARACTER=-3` (param: character entity-type string), `MISSED_BEAT=-4` (drops the groove chain but does not let enemies move), `TRAP=-5` (deprecated → `DELAY`), `SONG_ENDED=-6` (fires the `songEnd` event for that player), `DELAY=-7` (an action-less turn whose deferred logic runs after a real-time delay), `ASCEND=-8`, `PICKUP_LIMIT=-9` (sets pickup limit), `DISMISS_BOSS_SPLASH=-10`, `FRIENDLY_FIRE=-11`.
- **Result codes and helpers.** `Action.Result`: `INVALID=-2`, `FAIL=-1`, `IDLE=0`, `MOVE=1`, `ATTACK=2`, `DIG=3`, `SPELL=4`, `ITEM=5`, `UNSINK=6`, `INHIBIT=7`, `INTERACT=8`, `DELAY=9`, `CUSTOM=10`. `Action.lua:180-182`: `isResultSuccessful(result)` is `result and result > Action.Result.IDLE`—anything from `MOVE` upward counts, `INVALID`/`FAIL`/`IDLE` do not. `isAllowed(act)` (168-170) is `act >= 0` and the docs mark it deprecated (“Use `Ability.getActionFlags()`”); `isSystemAction(act)` is `act < 0` (172-174).
- **Helper behaviour (`Action.lua`).** `move(dx, dy)` (83-87) clamps/floors the vector to `[-1,1]` and converts it to a `Direction`; `getDirection(dx, dy)` (89-99) treats a dominant axis (`ax > ay*2` or the vertical equivalent) as orthogonal, otherwise diagonal. `getMovementOffset(direction)` (105-109) returns **two values** `(x, y)`; `dx` 111-113 and `dy` 115-117. `rotate(x, y, rotation)` 119-128, `rotateDirection` 134-138, `counterRotation(rotation) = (1 - rotation) % 8 + 1` 140-142. `isDirection` 144-146 (1..8), `isOrthogonalDirection` 148-150, `isDiagonalDirection` 152-154, `orthogonalize` 164-166 maps a diagonal to the left/right axis, `getAngle` 176-178.
- **Action packets (docs `overview/#action-packets`).** Fields: `playerID` (not an entity id; spectators have none), `actionID` (a Direction, Special or System value), `turnID` (logical song timestamp in integer 1/30-second units; rhythm-bound characters such as Cadence snap to the beatmap, Bard uses the raw song timestamp), `timestamp` (millisecond adjustment added to `turnID`), and arbitrary `args`. `overview/#turn-simulation` says a future turnID is processed via `turn.process()`; an arriving turnID at or before the current turn restores a snapshot and resimulates rapidly.
- **`CustomActions` (docs `modules/necro.game.data.CustomActions/`).** `CustomActionDefinition` fields: `id` (mandatory string, unique within the mod), `name` (defaults to a prettified ID), `keyBinding` (string or table of keys; nil disables binding), `handler(entity, args): integer` (in-turn; the gameplay validator/actor), `callback(playerID, args)` (in-turn), `callbackOrder` (handler order override), `abilityFlags` (integer bitmask of `Ability.Flag`), `clientOnly` (boolean; runs as a local tick hotkey), `perPlayerBinding`, `enableIf(playerID): boolean` (client precondition) and `argSupplier(playerID): any` (client-side argument computation). Subclasses: `ActionArgs` (`id`, `name`, `keyBinding`, `handler`, `argSupplier`), `SystemArgs` (`id`, `callback`, `callbackOrder`) and `HotkeyArgs` (`id`, `name`, `keyBinding`, `callback`, `callbackOrder`, `perPlayerBinding`, `enableIf`). Registration functions: `registerAction(args)`, `registerSystemAction(args)`, `registerSubBeatAction(args)` and `registerHotkey(args)`.
- **Registration, from `scripts/necro/game/data/CustomActions.lua` (145 lines).** `defineActionID` (15-21) uses `controls.Misc.extend` for a `clientOnly` non-per-player hotkey and otherwise `action.Special.extend(args.id, enum.entry(action.Special.builtInMax + 1, args))`. `initAbilityFlags` (23-25) is `ability.Flag.mask(args.abilityFlags or ability.Type.DEFAULT, args.handler and ability.Flag.ACTION_QUEUE or 0)`. `register` (33-81) sets the category to the loading mod's display name when not a mod-DLC entry, namespaces the handler name (`prefixWithNamespace("action_" .. args.id)`), clears the controls cache, and returns `id, function(playerID, arg) return gameInput.add(id, playerID, arg) end`. For a normal action it adds an `event.turn` handler (`callbackOrder or 'customActions'`) that calls `callback(actionData.playerID, actionData.args)` for each entry in `ev.actionMap[id]`. For `clientOnly` hotkeys it adds an `event.tick` handler (`'customHotkeys'`): with `perPlayerBinding` it loops local co-op player ids, checks `enableIf`, `controls.actionKey`, and calls `callback(playerID)` unless it returns `false`, consuming the key; without it, it checks the local player via `controls.miscKey`. Defaults: `registerAction` uses `ability.Type.DEFAULT` (83-87), `registerSystemAction` uses `ability.Type.SYSTEM` (89-93), `registerSubBeatAction` uses `ability.Type.SUB_BEAT` (95-99); `registerHotkey` (105-112) sets `clientOnly=true`, `globalBind=true`, `enableIf = not gameInput.isBlocked()` and `abilityFlags = ability.Flag.IGNORE_ACTION` (101-103).
- **Custom action runtime path.** `CustomActions.lua:114-130`: the client `addInput` handler at order `customAction` checks special actions; if the action is `clientOnly` or `enableIf(playerID)` fails, it suppresses the event; if `argSupplier` exists it sets `ev.args = argSupplier(playerID)`. `CustomActions.lua:131-143`: on `objectSpecialAction` (order `custom`), when `ev.result == nil` and a handler exists it calls `handler(ev.entity, ev.args)`. A `false` return leaves the result unset; a number becomes `ev.result`; any other non-false value becomes `action.Result.CUSTOM`.
- **`ClientActionBuffer` (`docs: modules/necro.client.ClientActionBuffer/`).** `addAction(playerID, turnID, actionID, time, args)` (`ClientActionBuffer.lua:120-136`) builds `ev = {playerID, turnID, time, action = args and {actionID, args} or actionID}`; if a turn is active it defers via `tick.registerDelay(addLocalAction, 'addLocalAction')`, otherwise it fires directly. Accessors: `getLatestTurnID` 138-140, `getTargetTurnID` 142-144 (returns `-1` when unset), `getTurnsInRange` 155-163 (normalises `{actionID,args}` entries), `getAction` 165-179 (returns `{playerID, action, time, args?}` or nil), `getTimeDifference` 181-185, `hasAction` 203-205, `findAvailableTurnID` 207+, `requestRollback` 225, `checkRollback` 243; sequence-sync helpers 261-310. Prefer CustomActions over direct buffer writes.

## How to do it

1. Pick the enum for the player intent (`Action.Direction`, `Action.Special`, `Action.System`). Use `Action.move(dx, dy)` when you only need a direction from a vector.
2. Define a bindable gameplay action at load time with `CustomActions.registerAction({id=..., name=..., keyBinding=..., handler=function(entity, args) ... return action.Result.X end})`. The handler runs in-turn and must return an `Action.Result` number.
3. Add `callback(playerID, args)` only when you need a turn-level callback after the action; it runs from the turn handler for each entry in `ev.actionMap[id]`. `abilityFlags` defaults to `ability.Type.DEFAULT`; add bits only after reading `Ability.Flag`.
4. For client-side UI keys use `registerHotkey` (it defaults to client-only, ignores gameplay flags and checks `gameInput.isBlocked()`); for an action invoked from code use the returned function or `gameInput.add(id, playerID, arg)`. `argSupplier` computes client-side `args`.
5. Inspect `ev.actionMap`/`ev.result` in turn handlers and use `Action.isResultSuccessful` rather than assuming the action applied; do not mutate the buffer directly for ordinary features.

## Minimal example

```lua
local action = require("necro.game.system.Action")
local customActions = require("necro.game.data.CustomActions")

local id, fire = customActions.registerAction({
    id = "DashRight",
    name = "Dash right",
    keyBinding = "Right",
    handler = function(entity, args)
        -- Called in-turn; mutate gameplay state through the usual systems here.
        return action.Result.MOVE
    end,
})

-- fire(playerList.getLocalPlayerID()) invokes it through gameInput.add
```

The field names and return pair follow `CustomActions.lua:33-87` and the manual; this action was not registered or tested in the game in this pass.

## Pitfalls and review checks

- Always return an `Action.Result` number from `handler`. `false` means “no result”; other non-number values become `CUSTOM`.
- `clientOnly` and `enableIf` suppress the input in the client `addInput` path (`CustomActions.lua:114-130`); they are not a security boundary for gameplay.
- Special/system enum values include runtime mod extensions with string keys; never hard-code numeric ids or reuse another mod's id.
- `isAllowed()` is deprecated in the manual; use `Ability.getActionFlags()`. `getMovementOffset` returns two values—assign both.
- `playerID`, `turnID` and an entity's id are different things; a packet identifies a player, not an entity.
- The in-turn handler is the safe place for gameplay mutation; `clientOnly`/hotkey callbacks run on the local tick. Do not decide shared outcomes from local timing (see [Beatmap](beatmap.md)).
- `ClientActionBuffer.addAction` bypasses the normal CustomActions validation; use it only with a clear rollback/late-action design.

## Open questions

- Not every `Ability.Flag` bit or `Ability.Type` value was enumerated in this pass; read the Ability manual page before choosing `abilityFlags`.
- The `CustomActionDefinition` descriptions were taken from the generated manual fields; optional-field edge cases were not exercised.
- No custom action or hotkey was registered in a live game run for this research.

## Official-mod examples (v0.14.0 — static source review only)

- **System action queue (Drift).** `CustomActions.registerSystemAction` returns `(actionID, fire)`; `fire(playerID,args)` is `GameInput.add`, and the callback runs later at the `turn` custom-actions order via `ev.actionMap[id]`. Drift stores small numeric payload arrays for `Drift_M`/`Drift_O`/`Drift_F`. [Drift study](../../official-mod-studies/drift.md)
- **Action-buffer steps (RC).** `rcStep.advance` uses `clientActionBuffer.findAvailableTurnID(...)` + `clientActionBuffer.addAction(playerID,turnID,actionID,0)`; undo sends a local reliable `UNDO` message then `serverActionBuffer.removeActions(...)` and `rollback.applySnapshot(initSnapshot)`. It reads `ev.message[5]` — an internal-looking hook. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.game.system.Action/`, `modules/necro.game.data.CustomActions/`, `modules/necro.client.ClientActionBuffer/`; `overview/#action-packets`, `#turn-simulation`, `#determinism`, `#in-turn-vs-out-of-turn`.
- Lua: `scripts/necro/game/system/Action.lua:8-37,83-188`; `scripts/necro/game/data/CustomActions.lua:15-145`; `scripts/necro/client/ClientActionBuffer.lua:120-310`; `scripts/necro/client/Ping.lua:706-730`.

Related: [Input](input.md) · [Timing](timing.md) · [Events](events.md) · [Topic index](../../topic-index.md)
