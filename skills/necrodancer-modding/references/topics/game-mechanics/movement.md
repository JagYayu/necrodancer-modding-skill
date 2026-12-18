---
topic: movement
title: Movement
group: game-mechanics
coverage: covered
---
# Movement

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

This page describes tile-to-tile movement of an entity: the `Move` entry points, its flag mask and `Move.Type` presets, the `movable` gate, the ordered `objectCheckMove` -> `objectMove` event pair, and the collision pre-check. Attack selection is covered by [Attackability](../game-mechanics/attackability.md), collision masks by [Collision](../game-mechanics/collision.md), and knockback by [Damage](../game-mechanics/damage.md).

## Verified notes

- **Entry points (docs-declared, source-reviewed).** `Move.absolute(entity, x, y, moveType)` fires `objectCheckMove` with `prevX`, `prevY`, `x`, `y`, `moveType` and fires `objectMove` only when the result is `Action.Result.MOVE` (`scripts/necro/game/system/Move.lua:45-65`). `relative` adds `dx`/`dy` to the current position and `direction` multiplies `action.getMovementOffset(direction)` by a distance that defaults to 1 (`Move.lua:67-77`). The docs list these functions under `docs: modules/necro.game.system.Move/#func-absolute`, `#func-relative` and `#func-direction`.
- **Default `moveType` is not a gameplay move.** The API default is `0` (no flags, no checks), while `movable.moveType` defaults to `Move.Type.NORMAL` (`docs: components/necro.game.data.component.character.CharacterComponents/#comp-movable`). `Move.getMoveType` returns the entity's `movable.moveType`, or the internal `defaultFlags` when there is no component (`Move.lua:85-87`).
- **Presets are precombined masks (source-reviewed).** `Move.Type.NORMAL` is the full default flags for ordinary movement; `FLYING` removes `COLLIDE_INTERMEDIATE` and `TWEEN_BOUNCE_FAIL`; `UNCHECKED` removes all collision flags; `KNOCKBACK` adds `INHIBIT_HEAVY` and `FORCED_MOVE`; `SLIDE` adds `TWEEN_SLIDE`; `TELEPORT` is `INHIBIT_FROZEN | TRACK_PREVIOUS_POSITION | COLLIDE_DESTINATION` (`Move.lua:32-43`). Docs numeric values are `NORMAL 790007`, `FLYING 789973`, `UNCHECKED 788871`, `KNOCKBACK 794615`, `SLIDE 790015`, `TELEPORT 2320` (`docs: modules/necro.game.system.Move/#enum-Type`).
- **Flags of interest.** `Move.Flag` is an `enum.bitmask` (`Move.lua:8-30`). Docs values: `TWEEN 1`, `TWEEN_BOUNCE_FAIL 2`, `TWEEN_BOUNCE_ATTACK 4`, `TWEEN_SLIDE 8`, `COLLIDE_DESTINATION 16`, `COLLIDE_INTERMEDIATE 32`, `ALLOW_PARTIAL_MOVE 64`, `INHIBIT_SUNKEN 128`, `INHIBIT_FROZEN 256`, `INHIBIT_HEAVY 512`, `HANDLE_ATTACK 1024`, `TRACK_PREVIOUS_POSITION 2048`, `FORCED_MOVE 4096`, `VOCALIZE 8192`, `TWEEN_QUARTIC 16384`, `TWEEN_HOP_FAIL 32768`, `TWEEN_MULTI_HOP 65536`, `TELEFRAG 131072`, `CONTINUOUS 262144`, `PLAY_SOUND 524288` (`docs: modules/necro.game.system.Move/#enum-Flag`). The ordinary `NORMAL` preset includes both collision steps and `HANDLE_ATTACK`.
- **Return shape.** The docs signature shows a boolean, but the source returns `ev.result, ev.partial` (`Move.lua:65`) — an `Action.Result` plus the partial-move flag. `Action.Result` values include `MOVE 1`, `ATTACK 2`, `DIG 3`, `SPELL 4`, `ITEM 5`, `UNSINK 6`, `INHIBIT 7`, `INTERACT 8`, `DELAY 9`, `CUSTOM 10`, `IDLE 0`, `FAIL -1`, `INVALID -2` (`Action.lua:51-65`). In Lua `-1` is truthy, so test `result == Action.Result.MOVE`.
- **Early exits.** If `x`/`y` equal the current position, or the entity is despawned, `Move.absolute` returns `Action.Result.FAIL` without firing an event (`Move.lua:45-48`). `backToPreviousPosition` does nothing without `previousPosition`; otherwise it calls `absolute` with the stored position and forces `FORCED_MOVE` unless a moveType was supplied (`Move.lua:79-83`).
- **Check order.** The built-in `objectCheckMove` handlers run in this order (`scripts/necro/game/object/ObjectEvents.lua:208-240`): moveType, frozen, descent, knockback, provokeOnProximity, sunken, previousPosition, windVoice, telefrag, telefragMultiTile, attackCheckTangible, attackInhibition, attackCheck, attackTargetFilter, grab, unstasisOnAttack, attackMove, attackCollision, attackTween, attackTriggers, attack, attackSound, collision, stasisOnMove, magicTile, soulMode, souls, success, failTween, unstasisOnCollision, tween. `objectMove` uses a different list (`ObjectEvents.lua:241-284`) beginning facing, autoCollect, position, tween, previousPosition and ending partial, soulLink, sprite, camera, focus, swipe, particles, sound, audioLoop, hasMoved.
- **Default success and position writes.** `applyDefaultResult` (order `success`) sets `ev.result = Action.Result.MOVE` when it is still nil (`Move.lua:99-103`). The `objectMove` handler at order `position` copies `ev.x`/`ev.y` into `position` (`Move.lua:113-119`); the `previousPosition` handler stores either the origin (`TRACK_PREVIOUS_POSITION`) or the destination (`Move.lua:120-131`). `INHIBIT_HEAVY` sets `ev.result` to `INHIBIT` (`Move.lua:132-139`).
- **Directional actions call Move only when no earlier result exists.** `event.objectDirection`'s `moveObject` handler (filter `movable`, order `move`) calls `Move.relative` with the event move type or the component's `moveType` only when `ev.result == nil` (`Move.lua:89-98`). This is the usual path from an action to a move; it is not the only caller of `Move.*`.
- **Collision pre-check.** `checkForPreMoveCollisions` (filter `collisionCheckOnMove`, order `collision`) returns immediately if `ev.result ~= nil`. It uses `collisionCheckOnMove.mask`; with `COLLIDE_INTERMEDIATE` it checks the first step, then loops over later steps until blocked and sets `ev.partial = true` (failing unless `ALLOW_PARTIAL_MOVE`). With only `COLLIDE_DESTINATION` it tests the destination; a blocked tile sets `ev.result = FAIL` (`scripts/necro/game/tile/Collision.lua:251-292`). A missing component skips the check entirely.
- **Attack pre-empts movement.** When an innate attack succeeds the check handler sets `ev.result = ATTACK` and points `ev.x`/`ev.y` at the attacked tile (`scripts/necro/game/character/Attack.lua:318-335`). Because `objectMove` is fired only for result `MOVE`, none of its move effects run (`Move.lua:58-62`).
- **`previousPosition` is not a general origin field.** The docs describe it as 'some definition of previous', updated by moves and some special actions, and note it is intended for enemy AI (`docs: components/necro.game.data.component.core.PositionComponents/#comp-previousPosition`). `TRACK_PREVIOUS_POSITION` decides whether a move keeps the origin (`Move.lua:120-131`).

## How to do it

1. Move with an explicit type: `Move.direction(entity, Action.Direction.RIGHT, 1, Move.Type.NORMAL)` for an ordinary step, or `Move.absolute` when the destination is already computed. Do not rely on the API's default `0` flags.
2. Use `Move.Type.TELEPORT` for a scripted teleport only after checking your own destination rules; it checks the destination but skips intermediate checks and tracks the previous position.
3. To veto or redirect movement, add a handler to `event.objectCheckMove` with a filter and an existing order such as `collision` or `success`, adjusting `ev.x`, `ev.y`, `ev.partial`, `ev.moveType` or `ev.result`. Use `event.objectMove` for post-move effects; do not assume it fires for attacks or inhibited moves.
4. For knockback use `Damage.knockback` or `Move.Type.KNOCKBACK` rather than inventing a flag combination; for a push that must beat heavy status see `INHIBIT_HEAVY` in the type preset.

## Minimal example

```lua
local Move = require "necro.game.system.Move"
local Action = require "necro.game.system.Action"

-- Source-inferred shape, not run in-game.
local result = Move.direction(entity, Action.Direction.RIGHT, 1, Move.Type.NORMAL)
if result == Action.Result.MOVE then
    -- objectMove ran and position was updated
elseif result == Action.Result.ATTACK then
    -- the move became an attack; no objectMove for this action
end

-- Deliberate no-check warp: pass flags explicitly.
Move.absolute(entity, targetX, targetY, Move.Type.TELEPORT)
```

## Pitfalls and review checks

- Calling `Move.relative`/`Move.direction` with no moveType passes `0`: no collision, no tween, no attack handling. Ordinary gameplay moves should pass `Move.Type.NORMAL` (or an explicit flag mask).
- Do not use `if Move.absolute(...) then` to mean 'moved': the first return is an `Action.Result`, and `FAIL` (-1) is truthy in Lua. Compare with `Action.Result.MOVE`.
- `objectMove` is conditional on result `MOVE`; effects that should also cover attacks belong on `objectCheckMove` or an attack event.
- `objectCheckMove` handlers can short-circuit later work: the collision handler skips when a result already exists, and `applyDefaultResult` skips when a result exists. Event order therefore matters.
- `objectMove` assumes an intact position contract. A handler that changes `ev.result` after position/other heavy effects have run can produce partial state; put vetoes early (for example at `collision`), not a late `success` handler.
- `previousPosition` is updated by other special actions too; do not use it as a generic 'spawn tile'.
- If you register a custom order string, its placement relative to built-ins is not defined by this reading. Prefer a known order value and a narrow filter.

## Open questions

- The docs signature says `Move.absolute` returns a boolean while the source returns `ev.result, ev.partial`; this page follows the source and treats the doc type as imprecise. A logged in-game call would confirm how callers consume it.
- No game run was performed for this page; all statements are doc-declared and source-reviewed only.
- The pipeline that produces `objectDirection` (input, AI, controllers) and the exact same-order tie-breaking between mod handlers were not inspected here.

## Sources read

- Docs: `modules/necro.game.system.Move/` (`#enum-Flag`, `#enum-Type`, `#func-absolute`, `#func-relative`, `#func-direction`, `#func-backToPreviousPosition`, `#func-getMoveType`); `components/necro.game.data.component.character.CharacterComponents/#comp-movable`; `components/necro.game.data.component.core.PositionComponents/#comp-position`, `#comp-previousPosition`; `events/object/#event-objectCheckMove`, `#event-objectMove`.
- Source: `scripts/necro/game/system/Move.lua:1-141`; `scripts/necro/game/tile/Collision.lua:251-292`; `scripts/necro/game/character/Attack.lua:318-335`; `scripts/necro/game/object/ObjectEvents.lua:208-284`; `scripts/necro/game/system/Action.lua:51-65`.
- Wiki: no page used for this page.
- Related: [Collision](../game-mechanics/collision.md), [Damage](../game-mechanics/damage.md), [Attackability](../game-mechanics/attackability.md), [Topic index](../../topic-index.md).
