---
topic: tiles
title: Tiles
group: game-content
coverage: covered
---
# Tiles

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

The tile runtime (`Tile`), `TileTypes` lookups, tile schema build events, tilesets and built-in floor definitions. Not covered: level layout (see [zones](zones.md)) or sprite authoring. Related: [traps](traps.md), [items](items.md).

## Verified notes

- **Runtime API (docs-declared: `docs: modules/necro.game.tile.Tile/`).** `Tile.get(x, y)`, `getInfo(x, y)`, `exists`, `set(x, y, id)`, `setType(x, y, type)`, `isSolid`, plus `getAtIndex`, `clearLevel`, `getRawTileMap` and level-bounds accessors. The docs define `setType` as changing the type "without changing its zone"; `getRawTileMap` is explicitly unsafe, for performance-critical direct access (`#func-setType`, `#func-getRawTileMap`).
- **IDs and zone-aware lookup (source-reviewed).** `tile.EMPTY = 0`; `Tile.setType` reads `zoneID` from the current `tile.getInfo(x, y)`, calls `tileTypes.lookUpTileID(type, zone)` and raises a did-you-mean error for unknown names (`scripts/necro/game/tile/Tile.lua:28,169-198`). `TileTypes` exposes `getTileInfo`, `lookUpZoneID`, `getTilesetName`, `lookUpTileID(tileName, zoneID)`, `lookUpTileIDByXML`, `getTilesets`, `listTileNames` and `reloadTileSchema`, among others (`docs: modules/necro.game.tile.TileTypes/`). Here `zoneID` is a tileset index, not a run zone number.
- **Setting a tile fires an event (source-reviewed).** `Tile.set`/`setType` go through `setTileIDAt`, which fires `tileChange` only when the ID differs, passing `x`, `y`, `index`, `type`, `info`, `oldType`, `oldInfo`. The tile map is written by the engine's own `updateTileMap` handler at order `tileMap`, not by `setTileIDAt` itself (`Tile.lua:145-165,323-325`). Documented `tileChange` order: `tileMap`, `vision`, `collision`, `entityEvents`, `transformation`, `targetPointer`, `grass`, `wire`, `visual` (`docs: events/tile/#event-tileChange`).
- **Other tile events (docs-declared).** `event.tileDig` order: `multiHit`, `sound`, `setTileType`, `digChain`, `unreveal`, `suppressDrops`, `drops`, `digEntity`, `doorHinges`, `travelRune`, `particles`. `event.tileMapSizeChange` order: `segments`, `tileMap`, `vision`, `light`, `tileVisuals`, `digMultiHit`, `minimap`, `objectMap`, `collision`, `targetPointer`; the source fires it with x/y/width/height and conversion tables (`docs: events/tile/#event-tileDig`, `#event-tileMapSizeChange`; `Tile.lua:83-139`).
- **Schema pipeline (docs-declared).** `event.tileSchemaBuild` runs `init` handlers, then `modify` and `finalize`. Then come `tilesetSchemaBuild` (`init`, `modify`), `tileSchemaProcess` (`localization`, `generate`, `validate`, `load`) and `tileSchemaUpdate` (`tileAnimations`, `visuals`, `tileGrowth`, `tileMap`, `regenerateLobby`, `resetVisuals`, `tileGrowthVisuals`) (`docs: events/tileSchema/`; order at `scripts/necro/game/tile/TileTypes.lua:8-31`). `reloadTileSchema()` sets a reload flag and calls `contentLoader.load()` (`TileTypes.lua:204-208`).
- **Adding a tile type (source-reviewed examples).** Handlers mutate the `tiles` table, e.g. `event.tileSchemaBuild.add("addLiquidFloors", "init", function(tiles) tiles.Water = { ... } end)` (`scripts/necro/game/data/tile/floors/Liquids.lua:6-82`). Fields used there include `dance`, `texture`, `type="floor"`, `xmlID`, `minimapColor`, `collision=collision.mask(collision.Type.FLOOR, collision.Type.LIQUID)`, `sink` and per-tileset `tilesets={Boss={editor=true}}`; `DeepWater` uses `inherit="Water"`, `Tar` sets `primaryTileset="Zone2"` and `customShiftTable`.
- **Hazard floors (source-reviewed).** `Hazards.lua:8-85` defines `HotCoals` (`idleDamage` with `turnDelay=1`, `damage={amount=2, type=damage.Flag.mask(damage.Flag.TERRAIN, damage.Flag.FIRE)}` and coal sounds), `Ice` (`slippery=true`), `Ooze` (`shrink=true`), `Lava` (`stepDamage={damage=999, type=TERRAIN|FIRE}`) and `Geyser`; collisions are `FLOOR|HAZARD` or `FLOOR|LIQUID` and several set `editor=false`.
- **Tilesets and overrides (source-reviewed).** `Tilesets.lua:5-57` registers `tilesets[0..7]` = Zone1, Zone2 (wallLight `WallMushroomLight`), Zone3Hot, Zone3Cold, Zone4, Boss, Zone5, Conductor (`WallLightBulb` for the last two), with name, textures, wall-light and color fields. `Floor.lua:107-130` shows per-tileset variation via `tilesets={Zone2={...}}`, `inherit` and `alias` (`scripts/necro/game/data/tile/floors/Floor.lua`).
- **IDs are not stable across schema changes (source-reviewed).** `tileSchemaUpdate`'s `translateLevelTiles` remaps live tile IDs through a name translation and fires `change` per tile; snapshots serialize tile names rather than raw IDs (`Tile.lua:238-270,299-317,336-360`). Re-lookup after a schema change instead of caching an ID.
- **Wiki context (wiki-only).** [Category:Tiles](https://necrodancer.miraheze.org/wiki/Category:Tiles) describes floor and wall types; its direct members include Hot Coals, Ice, Ooze, Tar, Walls and Water.

## How to do it

1. Read `modules/necro.game.tile.Tile/` and `TileTypes/`. Inspect with `tile.getInfo(x, y)`; set by name with `tile.setType(x, y, "Name")` or by `tile.set(x, y, tileTypes.lookUpTileID(name, zoneID))`.
2. Add a type top-level in an `event.tileSchemaBuild` `init` handler; copy the closest built-in under `scripts/necro/game/data/tile/floors/` (e.g. `Liquids.lua`).
3. Supply `type`, a unique `xmlID`, `texture`, `collision`, `minimapColor`; reuse with `inherit`/`alias`/`tilesets` as `Liquids.lua`/`Floor.lua` do.
4. Handle `tileChange`/`tileDig` per the docs order tables; the map write is the `tileMap`-ordered handler; unknown `setType` names throw.
5. Test in game (not done here), including a schema reload and save/load.

## Minimal example

Source-inferred from `Liquids.lua:6-22`; **not run in the game**. `xmlID=40000` and the texture path are placeholders.

```lua
local collision = require "necro.game.tile.Collision"
local minimapTheme = require "necro.game.data.tile.MinimapTheme"

event.tileSchemaBuild.add("addExampleWater", "init", function(tiles)
    tiles.ExampleWater = {
        dance = true, type = "floor", xmlID = 40000,
        texture = "ext/level/TEMP_floor_water.png",
        minimapColor = minimapTheme.Color.WATER,
        collision = collision.mask(collision.Type.FLOOR, collision.Type.LIQUID),
        sink = { enterSound = "waterIn", floor = "Floor", leaveSound = "waterOut" },
    }
end)
```

## Pitfalls and review checks

- `Tile.setType` uses the current tile's `zoneID`; the same name may be missing from another tileset, and unknown names throw (`Tile.lua:185-194`).
- The map write is the `updateTileMap` handler (order `tileMap`), so earlier `tileChange` handlers may still read the old value (`Tile.lua:145-165,323-325`).
- Re-setting the same ID does not fire `tileChange` (`Tile.lua:145-165`); guard mutating handlers against loops.
- `Tile.set` takes a numeric ID with no name validation; look it up and check nil. `getRawTileMap` bypasses events; use `tile.isSolid(x,y)` for collision (`Tile.lua:196-198`).
- After a schema change, `translateLevelTiles` remaps IDs; cached numeric IDs may point elsewhere and snapshots use names (`Tile.lua:238-270,336-360`).

## Open questions

- No game run was made; visuals, collision and timing are source-reviewed only.
- No generated docs page describes the tile-schema table shape; field names come from the data files cited above. Validation of optional fields was not checked.
- `tileDig`/`tileMapSizeChange` handler bodies, tile growth, animations and override precedence were not traced beyond the cited examples.

## Official-mod examples (v0.14.0 — static source review only)

- **Schema-level tile customisation.** RC uses `event.tileSchemaBuild` for its `RC_Void`/`RC_VoidSolid` tiles (`RCSchema.lua:77-89`); Drift adds `Drift_physics = {frictionOverride=1, accelerationFactor=.3}` to every slippery tile (`Drift.lua:1132-1141`). Both are schema hooks, not runtime tile edits. [RC study](../../official-mod-studies/rc.md) · [Drift study](../../official-mod-studies/drift.md)

## Sources read

- Docs: `modules/necro.game.tile.Tile/`, `TileTypes/`; `events/tile/`; `events/tileSchema/`; `events/object/`.
- Lua: `scripts/necro/game/tile/Tile.lua:28,83-360`; `TileTypes.lua:1-256`; `Liquids.lua:1-82`; `Hazards.lua:1-85`; `Floor.lua:107-130`; `Tilesets.lua:5-57`.
- Wiki: [Category:Tiles](https://necrodancer.miraheze.org/wiki/Category:Tiles).