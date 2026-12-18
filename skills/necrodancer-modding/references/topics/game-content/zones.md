---
topic: zones
title: Zones
group: game-content
coverage: covered
---
# Zones

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

The zone/depth/floor counters, `LevelSequence` / `CurrentLevel` options, the DLC-aware zone list, `ProceduralRun` sequence building (All Zones, Single Zone, reversal) and zone-driven enemy pools/spawn caps. Not covered: enemies ([enemies](enemies.md)) and tilesets ([tiles](tiles.md)).

## Verified notes

- **Three counters (docs-declared: `docs: modules/necro.game.level.CurrentLevel/`).** `getZone()` "starts at 1 and typically increments every 4 levels. Reversed for certain characters, starting at 4 or 5 and counting down every 4 levels"; `getDepth()` starts at 1 for all characters and typically increments every 4 levels; `getFloor()` starts at 1 per zone and typically resets on a new zone. Other accessors: `getLoopID()`, `isBoss()`, `getBossType()`, `isFinal()`, `isRunFinal()`, `isLoopFinal()`, `isSafe()`, `isProcedural()`, `getMode()`; `getDungeonLength()` is deprecated.
- **Zone enum carries content data (source-reviewed).** `LevelSequence.Zone` (`scripts/necro/game/level/LevelSequence.lua:38-92`) defines ZONE_1..ZONE_5 with `enemyComponent`, `tilesets` and `hardModeMinibosses`: ZONE_3 → `enemyPoolZone3`, tilesets `{Zone3Hot, Zone3Cold}`, minibosses `{Minotaur2, Nightmare2}`; ZONE_5 is visible/enabled only when `gameDLC.isAmplifiedLoaded()`. `getZoneCount()` returns 5 with Amplified, else 4 (`:94-96`); `getDefaultZoneList()` skips `enabled == false` entries and sorts (`:98-118`); `getLength()` reads the `LEVEL_SEQUENCE` room attribute (0 absent) and `getLoopID()` `sequence[#].loopID` (`:120-130`).
- **Sequence generation (source-reviewed).** `LevelSequence.generate(args)` shallow-copies args, resolves `mode = gameSession.Mode.data[ev.modeID]`, sets `offset = getLength()`, `ev.zones = getDefaultZoneList()`, merges `mode.generatorOptions` with `ev.options`, defaults seed 0 and loopID previous + 1, fires the ordered selector and returns `{options, sequence}` (`LevelSequence.lua:132-150`). Selector order starts `initSeed` and runs through `zoneOrder`, `initAllZones`, `initSingleZone`, …, `shuffle`, … to `markFinal`, `levelIndices` (`:12-36`; full list in source). `update(args)` appends to the room's LEVEL_SEQUENCE attribute (`:156-170`). Event fields include `options`, `sequence`, `modeID`, `runState`, `offset`, `rng` (`docs: .../#class-Event.LevelSequenceUpdate`).
- **ProceduralRun builds the sequence (source-reviewed).** `regularFloorCount = 3` (`scripts/necro/game/data/level/ProceduralRun.lua:15`). `addZone(sequence, zone, depth, floorCount)` appends per floor `{type = zone.generatorType or proceduralLevel.GENERATOR_TYPE, zone, depth = depth or zone, floor = floorNumber}` (`:130-139`); `addBoss` appends a boss for the last zone/depth/floor (`:141-155`). `initAllZones` (`options.type == proceduralLevel.GENERATOR_TYPE`, `options.zone == nil`) shuffles bosses from `getBossPool()` and adds every zone plus a boss (`:227-254`); `initSingleZone` adds only the given zone with a random boss. `applyZoneReversal(sequence, zoneList)` swaps zone numbers by list index (`:163-173`), `applyDepthReversal` flips depth (`:175-183`). `zoneOrder` reverses `ev.zones` when a player has `traitReverseZoneOrder` ("Reverses the order of zones in the run").
- **Modes (source-reviewed).** AllZones (`scripts/necro/game/data/level/AllZones.lua:9-27`): id `AllZones`, `extraEnemiesPerFloor = 3`, `generatorOptions = {type = proceduralLevel.GENERATOR_TYPE}`; `AllZonesSeeded` also exists. SingleZone (`SingleZone.lua:7-28`): id `SingleZone`, `visible = false`, `{singleZone = true, zone = 1, type = proceduralLevel.GENERATOR_TYPE}`.
- **Zone-driven content (source-reviewed).** `EnemyPools.lua` registers `enemyPoolZone1..5` filtered by tilesets Zone1, Zone2, Zone3Hot, Zone4, Zone5 (`scripts/necro/game/data/enemy/EnemyPools.lua:103,113,127,146,171`); `LevelGenerationComponents.lua:134-138` declares the matching components. `LevelEntityLoader.lua:84` selects `'enemyPoolZone'..level.zone`. `BossLevel.getMinions(componentName, zone)` uses `Zone.data[zone].enemyComponent`, queries `ecs.getEntityTypesWithComponents`, sorts by order, then falls back (`BossLevel.lua:154-183`). `zoneSpawnCaps.caps` adjusts a spawn cap per zone (`docs: .../BossComponents/#comp-zoneSpawnCaps`), used by `DeathMetal.lua:206` via `getZone()`.
- **Wiki context (wiki-only).** [Zone 1](https://necrodancer.miraheze.org/wiki/Zone_1) is the first area and the starting zone for most characters' All Zones runs; like other zones it has three regular levels and a boss floor. [Zone 3](https://necrodancer.miraheze.org/wiki/Zone_3) lists Music, Generation, Monsters and Strategy; [Category:Zones](https://necrodancer.miraheze.org/wiki/Category:Zones) collects Zone 1–5. Only skimmed for leads.

## How to do it

1. Query with `currentLevel.getZone()`; use `getDepth()` / `getFloor()` for progression, never derive one from another (reversed characters break that math).
2. Do not hard-code 4 or 5 zones: call `levelSequence.getZoneCount()` / `getDefaultZoneList()` and check `gameDLC.isAmplifiedLoaded()` for Zone 5.
3. React in `event.levelSequenceUpdate` at a position from the documented order (`LevelSequence.lua:12-36`); `levelIndices` sees the finished sequence, while zone-order edits belong to `zoneOrder` / `reverseZones`.
4. Test normal, All Zones, Single Zone, a reversed character and without the Amplified DLC. Not done for this page.

## Minimal example

Source-inferred from `LevelSequence.lua:12-36` and the `event.levelSequenceUpdate` docs fields; **not run in the game**. Place it at top level; it only logs.

```lua
local levelSequence = require "necro.game.level.LevelSequence"

event.levelSequenceUpdate.add("logZones", "levelIndices", function(ev)
    for i, entry in ipairs(ev.sequence) do
        if entry.zone then
            print(i, "zone", entry.zone, "depth", entry.depth, "floor", entry.floor)
        end
    end
end)
```

## Pitfalls and review checks

- `getZone()` is not `getDepth()`: reversed characters start at 4 or 5 and count down every 4 levels, while `getDepth()` always starts at 1 (docs CurrentLevel).
- Tile `zoneID` is a tileset index (`TileTypes.getTilesetName`), not `CurrentLevel.getZone()`; Zone 3 uses both `Zone3Hot` and `Zone3Cold` (`LevelSequence.lua:38-92`).
- The zone list is DLC-aware: ZONE_5 has `visible = enabled = gameDLC.isAmplifiedLoaded()` and `getDefaultZoneList()` drops disabled entries (`LevelSequence.lua:94-118`).
- `initAllZones` runs only when `options.type` is procedural and `options.zone` is nil; a mode leaving `zone` set goes to `initSingleZone` (`ProceduralRun.lua:227-254`).
- Bosses are shuffled per run; do not assume a fixed boss. `hardModeMinibosses` is extra enum data, not the normal pool.

## Open questions

- No game run was made; all behaviour above is docs-declared or source-reviewed.
- Whether mods can add a new `LevelSequence.Zone` enum value was not established.
- Where the regular floor count is raised from the `regularFloorCount = 3` default (docs mention "up to 3-5") was not traced.
- `storyBosses`, `bossRush`, `training` and `shuffle` bodies were not read in full; the wiki All Zones page was not read.

## Sources read

- Docs: `modules/necro.game.level.CurrentLevel/`, `LevelSequence/`, `LevelGenerator/`, `ProceduralLevel/`; `BossComponents/#comp-zoneSpawnCaps`; `LevelGenerationComponents/#comp-enemyPoolZone1`.
- Lua: `scripts/necro/game/level/LevelSequence.lua:1-209`; `scripts/necro/game/data/level/ProceduralRun.lua:1-385`, `AllZones.lua:9-27`, `SingleZone.lua:7-28`; `EnemyPools.lua:103-171`; `LevelGenerationComponents.lua:134-138`; `LevelEntityLoader.lua:84`; `BossLevel.lua:154-183`; `DeathMetal.lua:206`.
- Wiki: [Zone 1](https://necrodancer.miraheze.org/wiki/Zone_1), [Zone 3](https://necrodancer.miraheze.org/wiki/Zone_3), [Category:Zones](https://necrodancer.miraheze.org/wiki/Category:Zones).