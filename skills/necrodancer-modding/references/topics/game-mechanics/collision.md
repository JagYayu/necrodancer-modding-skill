---
topic: collision
title: Collision
group: game-mechanics
coverage: covered
---
# Collision

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The tile collision bitmask system: `Collision.Type`, `Collision.Group`, the per-tile `collisionMap`, `Collision.check`/`getAt`, the `objectUpdateCollision` pass and the `objectCheckMove` pre-move check. It does not cover movement flags in general ([Movement](../game-mechanics/movement.md) does) or the visual shapes of hazards. Wall lights, etc. are unrelated to this map.

## Verified notes

- **Type bits (docs-declared).** `Collision.Type` is an `enum.bitmask`: `NONE 0`, `WALL 1`, `OBJECT 2`, `PLAYER 4`, `ENEMY 8`, `CHARACTER 12`, `BORDER 16`, `FLOOR 32`, `HAZARD 64`, `LIQUID 128`, `EXIT 256`, `TRAP 512`, `ITEM 1024`, `FIXTURE 2048`, `FAMILIAR 4096`, `PREBOSS 8192`, `LUCK 16384`, `CRATE 32768`, `ORB 65536`, `DOOR 131072` (`scripts/necro/game/tile/Collision.lua:40-61`; `docs: modules/necro.game.tile.Collision/#enum-Type`). `CHARACTER` is a literal legacy alias for `PLAYER | ENEMY`.
- **Groups are predefined unions.** Source: `characterFlags = CHARACTER | ORB`; `solidFlags = WALL | OBJECT | characterFlags`; `placementFlags = solidFlags | HAZARD | LIQUID | EXIT`. Values from the docs: `CHARACTER 65548`, `SOLID 65551`, `IGNORE_WALLS 65566`, `UNSAFE 704`, `WEAPON_CLEARANCE 8195` (`WALL|OBJECT|PREBOSS`), `ENEMY_PLACEMENT 65999`, `ITEM_PLACEMENT 67087`, `PLAYER_PLACEMENT 67535` (`Collision.lua:63-78`; `docs: modules/necro.game.tile.Collision/#enum-Group`).
- **The map is OR-ed per tile.** A module-level `collisionMap` holds one integer per tile. `updateTile(x, y)` builds it from `tile.getInfo(x, y).collision or emptyTileMask` and then ORs the `collision.mask` of every entity at that tile (`objectMap.entitiesWithComponent(x, y, 'collision')`) (`Collision.lua:80-112`). `emptyTileMask = bitNot(0)` means all bits set; a missing or out-of-bounds tile therefore collides with any non-zero query mask.
- **`check` and `getAt`.** `Collision.check(x, y, mask)` returns `bitAnd(collisionMap[index] or emptyTileMask, mask or Collision.Group.SOLID) ~= 0` (`Collision.lua:124-128`). So the default mask is `SOLID`, and the answer is 'any overlap', never 'all bits'. `Collision.getAt(x, y)` returns the raw composed mask, defaulting to `emptyTileMask` outside the map (`Collision.lua:243-245`).
- **Mutation is through `setMask` or events.** `Collision.setMask(entity, mask)` writes `entity.collision.mask` only when it actually changed and calls `updateTile` at the current position (`Collision.lua:235-241`). Direct field writes leave the cached map stale. The docs mark `collision.mask` as computed; use an `objectUpdateCollision` handler or this helper.
- **Maintenance events (source-reviewed).** Map updates are driven by `objectTangible` (`addToCollisionMap`), `objectMove` (`moveCollisionMap`, only while `gameObject.tangible`), `objectIntangible` (`remove`), their multi-tile counterparts, `tileChange` (`updateCollisionMap`) and `tileMapSizeChange` (recreate), plus snapshot save/load (`Collision.lua:293-375`). `objectMove` removes the old tile's mask, recomputes it and adds at the new tile.
- **`collision.update` resets computed masks from the prototype.** `Collision.update(entity)` copies the entity's initial `collision` data into `mask`, `checkOnMove`, `checkOnTeleport` and `checkOnAttack`, then fires `objectUpdateCollision` (`Collision.lua:458-468`). It runs on spawn (player-collision setting), after conversion, on equip/unequip (item collision) and on schema reload (`Collision.lua:474-525`). Component defaults from the docs: `collision.mask = ENEMY`; `collisionCheckOnMove.mask = Group.SOLID`; `collisionCheckOnAttack.mask = Group.WEAPON_CLEARANCE`; `collisionCheckOnTeleport.mask = 0`; `collisionCheckPlayerSetting.remove = PLAYER` (`docs: components/necro.game.data.component.core.CollisionComponents/`).
- **Pre-move check.** The handler `checkForPreMoveCollisions` (filter `collisionCheckOnMove`, order `collision`) returns early when `ev.result ~= nil`. It reads `collisionCheckOnMove.mask`. With `COLLIDE_INTERMEDIATE` it normalises the target to the first step (cardinal or diagonal) and walks the remaining steps while the mask stays free; a blocked later step sets `ev.partial = true` and fails the move unless `ALLOW_PARTIAL_MOVE` is set. With only `COLLIDE_DESTINATION`, a blocked destination sets `ev.result = FAIL` (`Collision.lua:251-292`). `FAIL` is `-1`; compare it by equality.
- **The map only blocks when the mover asks.** `Move.Type.NORMAL` includes both collision flags and `ALLOW_PARTIAL_MOVE`, but the raw `Move.absolute` default `moveType = 0` skips the check entirely. A component without `collisionCheckOnMove` also skips it. These interactions are on [Movement](../game-mechanics/movement.md).
- **Player collision setting.** `Collision.arePlayerCollisionsEnabled()` reads the `playerCollisions` setting (`Collision.lua:247-249`), whose default is `not gameDLC.isSynchronyLoaded()` (`Collision.lua:34-39`). When disabled, `objectUpdateCollision` (handler `noPlayerCollision`) removes `PLAYER` from `checkOnMove` and `checkOnTeleport` on entities with `collisionCheckPlayerSetting`; the same handler also removes it when the level is a lobby and single-player mode is not active (`Collision.lua:409-417`).
- **Placement helpers.** `findNearbyVacantTile(x, y, mask, offsets, limit)` defaults to `PLAYER_PLACEMENT` and a fixed offset ring: the origin, four cardinals, four diagonals, then ±2 cardinals; it returns the first free tile, otherwise the input tile (`Collision.lua:186-205`). `getVacantTiles(entity, minDistance, maxDistance, radius, noAlign, mask)` scans a square of `radius` (default `ceil(maxDistance) - 1`), keeps points with strictly greater minimum and strictly smaller maximum squared distance, optionally excludes axis-aligned points, shuffles with the entity's RNG, and drops tiles that fail the mask or lie within distance 4 of a nearest hostile (`Collision.lua:207-233`).

## How to do it

1. Ask the map, not the entities: `Collision.check(x, y, mask)` (default `SOLID`) for a yes/no, or `Collision.getAt(x, y)` for the raw mask. Test a clearance with `Collision.check(x, y, Collision.Group.WEAPON_CLEARANCE)`.
2. To give an entity a different body size, add/remove bits through an `objectUpdateCollision` handler and call `Collision.update(entity)`. To simply flip its active mask use `Collision.setMask(entity, Collision.mask(Collision.Type.WALL, Collision.Type.OBJECT))` (the module exposes `mask` as the Type helper).
3. To choose a spawn point, use `Collision.getVacantTiles(...)` or `Collision.findNearbyVacantTile(...)`, then treat the result as a candidate — the helpers do not reserve the tile. Re-check after placing.
4. To block a particular move while keeping other collisions, add an `objectCheckMove` handler at an early order and set `ev.result` to your own `Action.Result` (or `FAIL`) only for your conditions.

## Minimal example

```lua
local Collision = require "necro.game.tile.Collision"

-- Source-inferred shape, not run in-game.
if Collision.check(x, y) then
    -- blocked by at least one SOLID-group bit
end
if not Collision.check(x, y, Collision.Group.PLAYER_PLACEMENT) then
    local spots = Collision.getVacantTiles(entity, 1, 4)
    -- spots is a shuffled candidate list; placement is not reserved
end
local solidness = Collision.mask(Collision.Type.WALL, Collision.Type.OBJECT)
Collision.setMask(entity, solidness)
```

## Pitfalls and review checks

- Masks combine by OR. `check(x, y, Collision.Type.ENEMY)` returns true for any tile whose mask contains ENEMY plus anything else; it does not require the tile's exact mask to equal ENEMY.
- Out-of-bounds coordinates read `emptyTileMask` and therefore report collision. Do not use `Collision.check` as a level-bounds test without an explicit boundary check.
- `Collision.check` default is `SOLID`; passing `nil` is not 'check nothing'. Conversely `move.Flag` defaults to 0, so a zero moveType bypasses the map entirely.
- `collision.mask` is advertised as computed. If you write it without `Collision.setMask` or a subsequent update, the per-tile cache still shows the old bits.
- `Collision.update` also re-runs item, boss and status handlers. Calling it at the wrong moment can undo your manual adjustment if your adjustment is not expressed as a component the pass reads.
- `getVacantTiles` excludes points near hostiles and may return an empty list. It also has strict bounds (`min < d² < max`); a distance equal to the bound is excluded.
- The helpers do not guarantee a tile stays free. Another entity can move into it before you spawn; validate immediately before placement.

## Open questions

- The bodies of collision-changing item components and the full per-item collision list were not read. Only the default fields and the shape of the update pass are given.
- No game run was performed; all statements are docs-declared or source-reviewed.
- The exact list of all callers of `Collision.update` beyond the files cited (spawn, conversion, equipment, schema reload) was not exhaustively enumerated.

## Sources read

- Docs: `modules/necro.game.tile.Collision/` (`#enum-Type`, `#enum-Group`, `#func-check`, `#func-getAt`, `#func-setMask`, `#func-update`, `#func-getVacantTiles`, `#func-findNearbyVacantTile`, `#func-arePlayerCollisionsEnabled`); `components/necro.game.data.component.core.CollisionComponents/` (`#comp-collision`, `#comp-collisionCheckOnMove`, `#comp-collisionCheckOnAttack`, `#comp-collisionCheckOnTeleport`, `#comp-collisionCheckPlayerSetting`, `#comp-itemCollision`, `#comp-itemCollisionCheckOnMove`, `#comp-itemEquipmentCollision`, `#comp-disappearOnCollision`).
- Source: `scripts/necro/game/tile/Collision.lua:1-527` (main sections read); `Move.lua:30-43` for the preset flags.
- Wiki: not used for this page.
- Related: [Movement](../game-mechanics/movement.md), [Tangibility](../game-mechanics/tangibility.md), [Attackability](../game-mechanics/attackability.md).
