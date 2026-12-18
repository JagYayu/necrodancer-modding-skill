---
topic: level-generation
title: Level generation
group: game-mechanics
coverage: covered
---
# Level generation

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How the game produces a `Level.Data` from a `LevelGenerator.Options` table: the `LevelGenerator.generate(options, async)` dispatch, the extendable `LevelGenerator.Type` enum, the asynchronous generator protocol (`ev.async`), the built-in generators and their options, and the ordered `event.levelLoad` pipeline that turns the resulting data into a live level. Related: [Segments](../game-mechanics/segments.md), [Level completion](../game-mechanics/level-completion.md), [Extra modes](../game-mechanics/extra-modes.md), [Zones](../game-content/zones.md), [Events](../technical-concepts/events.md), [Enumerations](../technical-concepts/enumerations.md).

## Verified notes

- **Entry point.** `scripts/necro/game/level/LevelGenerator.lua` is 23 lines: it builds the `levelGenerateSelector = enumSelector.new(event.levelGenerate, nil, {catchErrors = true})` (source line 15), declares the extendable `Type = enum.string({})`, and in `generate(options, async)` creates `ev = {options = options, async = async}`, calls `levelGenerateSelector.fire(ev, options.type)` and returns `ev.level, ev.async` (`17-23`). Because dispatch is keyed by the `options.type` enum value, registering a handler for a new type is how you add a generator. The docs give the event contract: `options` is the input, `level` is the output to store, `async` is the output that means “re-fire me”; `events/generate/#event-levelGenerate` explains that the event **re-fires until `async` is nil**.
- **Options and result types (docs).** `LevelGenerator.Options` fields: `number` (1-indexed sequential id in the whole run, preserved across sub-runs), `type`, `modeID`, `isFinal?` (completing counts as victory/ends the run), `isLoopFinal?` (victory for the current loop), `initialCharacters?`, `seed`, `runState`, `loopID` (1-indexed sub-run counter), `overridePastLevels?` (a `Level.Data`), `primaryPlayerID?`. The result is `Level.Data` (below). The docs page `modules/necro.game.level.LevelGenerator/` also contains classes `Event.LevelGenerate` (`options`, `level?`, `async?`) and `Type`.
- **Generator types in source.** Each generator extends the string enum: `proceduralLevel.GENERATOR_TYPE = levelGenerator.Type.extend('Necro')` (`scripts/necro/game/data/level/ProceduralLevel.lua:26`); `'Boss'` (`BossLevel.lua:39`), `'CustomDungeon'` (`DungeonLoader.lua:17`), `'MultiChararacter'` [sic] (`MultiCharChoiceRoom.lua:19`), `'Test'` (`TestLevel.lua:12`), `'Training'` (`TrainingLevel.lua:11`), `'Void'` (`VoidLevel.lua:9`); the CryptArena mod adds its type in `mods/CryptArena/CryptArena/lib/LibLevelGen/LibLevelGen.lua` at `592` (name built from `generatorType`) and a lobby override at `VersusLobby.lua:267`. The docs enumerate `Type` members `Boss`, `CustomDungeon`, `MultiChararacter`, `Necro`, `Test`, `Training`, `Void`, `CryptArena_libLevelGen_CryptArena`.
- **Built-in handlers and their add syntax.** Source registrations use `event.levelGenerate.add("name", generatorType, function(ev) … end)`, e.g. `ProceduralLevel.lua:265` `"generateProceduralLevel"`, `BossLevel.lua:989` `"generateBossLevel"`, `DungeonLoader.lua:69` `"generateDungeonLevel"`, `MultiCharChoiceRoom.lua:25` `"generateMultiCharacterChoiceRoom"`, `TestLevel.lua:24` `"generateTestLevel"`, `TrainingLevel.lua:91` `"generateTrainingLevel"`, `VoidLevel.lua:25` `"void"`, and `LibLevelGen.lua:592` `event.levelGenerate.add(nil, generatorType, function(ev) … end)`. The docs order list is `CryptArena_overrideLobbyLevel`, `CryptArena_CryptArena1`, `generateBossLevel`, `generateDungeonLevel`, `generateMultiCharacterChoiceRoom`, `generateProceduralLevel`, `generateTestLevel`, `generateTrainingLevel`, `void` (docs `events/generate/#event-levelGenerate`).
- **How an async generator runs (source).** `ProceduralLevel.lua:265-294` is the worked example. On the first fire `ev.async` is nil: it copies options, computes `activeTraits = proceduralRun.getPlayerCharacterBitmask(traitChars)`, sets `amplified`/`synchrony` from `gameDLC`, resets `runState.shopkeeperDead = false`, calls `necroLevel.init(gameXML.getXMLString())` and sets `ev.async = {id = necroLevel.generate(parameters), parameters = parameters}`. On later fires it polls `necroLevel.pollLevel(ev.async.id)`; when level data is ready it sets `ev.level = convertLevelData(ev.async.parameters, levelData)` and then `ev.async = nil`. The consequence for any generator: return without a level until ready, assign `ev.level` exactly once, and clear `ev.async`; the docs' “re-fires until async is nil” is the contract.
- **Client transition loop.** `scripts/necro/client/GameSession.lua:423-459`’s `runLevelGenerator` calls `levelGenerator.generate(transition.levelOptions, transition.generationAsyncState)`, stores the returned async state back onto the transition, and when level data appears sets `uniqueID` and uploads the `DUNGEON` resource. This is why `async` must be plain data the caller can retain between frames (the procedural generator stores id and parameters).
- **Procedural options (docs).** `ProceduralLevel`’s option class adds `depth`, `zone`, `floor`, `boss` (a `Boss.Type`), `singleZone` (boolean), `extraRoomCount` (number), `amplified` (boolean), `hardMode` (boolean) and `playerOptions` (`Level.PlayerOptions`). Source: `amplified` is set by the engine from `gameDLC.isAmplifiedLoaded()` in the handler (`ProceduralLevel.lua:273`), and `runState.shopkeeperDead` is reset there too. Other generator option classes exist, e.g. `Boss` {`boss`, `depth`, `zone`, `floor`}, `Training` {`enemyType`, `zone`}, `CustomDungeon` {`fileName`, `number`}, `MultiCharChoiceRoom` {`choosableCharacters`, `lockedCharacters`, `columns`} (docs).
- **From procedural data to `Level.Data` (source).** `ProceduralLevel.lua:232-234` builds the name from `options.floor` as `string.format('%s-%s', options.zone or options.depth, options.floor)`. `convertLevelData` (`236-263`) passes `levelUtils.new(parameters, {isNecroLevel = true, isProcedural = true, name, nameColor = ZoneColor[zone], segments = {mainSegment}, extraRoomCount, extraRoomSize, secretRoom, entities, runState, tileMapping, music = {zone, floor}, rooms, cutscenes})`. That table shape matches the user-facing `Level.Data` classes: `Level.Base` has `number`, `depth`, `zone`, `floor`, `boss`, `loopID`, `isFinal`, `isLoopFinal`, `isProcedural`, `name?`, `nameColor?`, `playerOptions?`, `restartTarget?`, `music`; `Level.Data` adds `tileMapping`, `borderTile?`, `segments`, `entities`, `runState?`, `cutscenes?`, `customBoss?`, `customRules?`, `cameraMode?`; `Level.Segment` has `Rectangle bounds`, `integer[] tiles` and `integer[]? wires`; `Level.Entity` has `type`, `x`, `y`, `attributes?`, `inventory?`, `priceTag?`; `Level.TileMapping`, `Level.Entity.Attribute` and `Level.PlayerOptions` are also documented.
- **Loading is a separate ordered pass.** `scripts/necro/game/level/LevelLoader.lua` builds `levelLoadSelector` over `event.levelLoad` (`10-56`) and `load(dungeon, levelIndex)` takes `dungeon.levels[levelIndex]` after validating `dungeon.levels`; if the entry is not a table it logs a warning, otherwise it fires `levelLoadSelector.fire(utils.fastCopy(level))` (`58-70`). `event.gameStateLevel`’s `"loadLevel"` handler loads `resources.getData(netplay.Resource.DUNGEON)` inside `xpcall` and opens the `gameError` menu on failure (`78-89`); `applyCompatibilityAliases` fills `ev.number` from `ev.number or ev.num or 1` (`90-93`). The `levelLoad` order list in source starts `compatibility`, `restartTarget`, `currentLevel`, `playerCache`, `regions`, `spawnPlayers`, `characterOverrides`, `spectator`, `random`, `runState`, `levelBounds`, `tileMap`, `levelBorder`, `areas`, `segments`, `markers`, `tileConnections`, `proceduralLevelTweaks`, `enemySubstitutionsEarly`, `enemySubstitutions`, `enemySubstitutionsLate`, `enemySubstitutionsCoop`, `enemyBans`, `innatePeace`, `peaceRing`, `gigantify`, `trapdoorRemoval`, `entities`, `tileInteractions`, `progression`, `shrines`, `secretRoom`, `customLevelTweaks`, `runStateRemoval`, `initialItems`, `extraEntities`, `activationRange`, `hardModeMinibosses`, `boss`, `camera`, `tileGrowth`, `music`, `musicLayer`, `training`, `lobbyLevel`. The docs `events/level/#event-levelLoad` order list is the one to consult before choosing an order slot.
- **Other generation events (docs).** `events/generate/` also documents `event.generateShopItems` (order `all`, `SuperSecretShopkeeper`, `bloodShop`, `generateFoodShop`, `glassShop`, `normalShop`) and `event.lobbyGenerate`. These are distinct from `levelGenerate`; the docs page confirms their names and order lists only.

## How to do it

1. **Add a generator for a new `options.type`.** Extend the enum with `local myType = LevelGenerator.Type.extend("MyModType")`, register `event.levelGenerate.add("myModGenerator", myType, handler)`, and in the handler fill `ev.level` with a `Level.Data`-shaped table (tile mapping, segments, entities, …). If the work takes more than one fire, set `ev.async` to a plain state table and clear it once `ev.level` is set.
2. **Hook an existing generator’s output.** Use the `levelLoad` ordered selector with a meaningful neighbor: e.g. `event.levelLoad.add("myModExtraEntities", "extraEntities", function(ev) … end)` or an order around `entities`/`proceduralLevelTweaks`. The selector receives a fast copy of the level table (`58-70`), so edit the fields on `ev` rather than keeping a reference to what `load` was passed.
3. **Change procedural parameters.** Supply `depth`, `zone`, `floor`, `extraRoomCount`, `boss`, `singleZone`, `hardMode`, `playerOptions` on the options table per the docs. The engine owns `amplified` and the run-state flags in the procedural handler (`273`); do not assume a value you set for those survives.
4. **Do not call `levelLoad` yourself.** `LevelLoader.load(dungeon, levelIndex)` expects `dungeon.levels` and a valid index; invalid entries only log a warning (`58-70`). If you need to trigger a transition, drive the normal level-completion flow (see [Level completion](../game-mechanics/level-completion.md)), not the loader.
5. **Check the handler’s return shape against the docs before running.** `event.levelGenerate` says the event re-fires until `async` is nil; a missing `ev.level` on the final fire or a lingering `ev.async` table means an endless re-fire. The built-in generator at `ProceduralLevel.lua:265-294` is the reference ordering for init, poll, convert and clear.

## Minimal example

```lua
local LevelGenerator = require "necro.game.level.LevelGenerator"

-- Source-derived shape (not run in-game): register a custom level type.
local myType = LevelGenerator.Type.extend("MyModType")

event.levelGenerate.add("myModGenerator", myType, function(ev)
    if not ev.async then
        ev.async = { step = 1 } -- plain state returned to the caller for the next fire
        return
    end
    ev.level = myLevelData -- a Level.Data table: tileMapping, segments, entities, ...
    ev.async = nil
end)

-- Ordered post-generation edit: choose a slot documented for event.levelLoad.
event.levelLoad.add("myModExtraEntities", "extraEntities", function(ev)
    -- ev is the level table; add or inspect ev.entities here
end)
```

## Pitfalls and review checks

- **Async state must survive between calls.** `GameSession.runLevelGenerator` stores the returned `ev.async` and passes it as the next call’s `async` argument (`GameSession.lua:423-459`). Putting functions or transient engine handles in it is not a documented contract; the procedural generator stores only `{id, parameters}`.
- **Only `options.type` selects the generator.** `LevelGenerator.generate` does not inspect `options.modeID`; it fires `levelGenerateSelector` keyed on `options.type` (`17-23`). Two modes sharing a generator must be distinguished inside your handler or via `modeID`.
- **`levelLoad` gets a copy.** `load` calls `utils.fastCopy(level)` before firing (`58-70`). Mutating a cached table, or expecting `dungeon.levels[index]` to have changed, will not work; mutate `ev` fields in your handler.
- **Order slots decide what you see.** `levelLoad` has many neighbours (`spawnPlayers`, `segments`, `entities`, `initialItems`, `extraEntities`, `boss`, `music`, …). An inventory or entity added after its consumer order runs will not be processed. The docs order table is authoritative over the source sequence above.
- **`levelLoad` errors.** The level data resource is loaded with `xpcall` and failure opens the `gameError` menu (`78-89`); a malformed `Level.Data` can therefore surface as a load error rather than a normal exception. Validate `tileMapping`/`segments`/`entities` shapes against the class docs first.
- **`ev.number` is filled via compatibility aliases.** If your data omits `number`, `applyCompatibilityAliases` takes `ev.num` or defaults to 1 (`90-93`). A level table without an explicit index will look like level 1.
- **No dedicated wiki page used.** The wiki has no dedicated “Level generation” API article; wiki’s zone/changelog prose was not used as API evidence here.

## Open questions

- No game run was performed; all statements are docs-declared or source-reviewed.
- The body of `levelLoadSelector` handlers beyond the three short source excerpts was not read; the order list is from the selector declaration and the docs page, not executor-level validation.
- `GameSession`’s error/timeout path for a generator that never clears `async` was not read.
- The docs option classes for non-procedural generators were recorded by name only; their field lists were not audited beyond the examples listed.
- `event.generateShopItems`/`event.lobbyGenerate` handler fields were not read.
- No mod-authored `levelGenerate` handler outside the CryptArena mod was found in the dump, so the custom-generator example is inferred from the engine handlers and docs contract.

## Official-mod examples (v0.14.0 — static source review only)

- **Presentation mode with a void generator (RC).** `gameSession.registerMode` with `generatorOptions={type=VoidLevel.GENERATOR_TYPE}`, `seedMode=NONE`, `progressionEnabled=false`, `levelTransitionsEnabled=false`, `recordReplays=false`; `RCLevel.lua:15-52` builds a 230-entry tile table and `chapter/RC01Intro.lua:143-174` fills bounds. This is a staged demo arena, not a general level generator. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Docs: `modules/necro.game.level.LevelGenerator/` (`Options`, `Event.LevelGenerate`, `Type`, `generate`); `modules/necro.game.data.level.ProceduralLevel/` (Options); `modules/necro.game.level.LevelLoader/` (`Level.Base`, `Level.Data`, `Level.Segment`, `Level.Entity`, `Level.TileMapping`, `Level.PlayerOptions`); `events/generate/#event-levelGenerate`; `events/generate/` (`generateShopItems`, `lobbyGenerate`); `events/level/#event-levelLoad`.
- Lua: `scripts/necro/game/level/LevelGenerator.lua:15-23`; `scripts/necro/game/data/level/ProceduralLevel.lua:26,232-294`; `ProceduralLevel.lua:273`; `BossLevel.lua:39,989`; `DungeonLoader.lua:17,69`; `MultiCharChoiceRoom.lua:19,25`; `TestLevel.lua:12,24`; `TrainingLevel.lua:11,91`; `VoidLevel.lua:9,25`; `mods/CryptArena/CryptArena/lib/LibLevelGen/LibLevelGen.lua:592`; `mods/CryptArena/CryptArena/game/lobby/VersusLobby.lua:267`; `scripts/necro/game/level/LevelLoader.lua:10-56,58-70,78-89,90-93`; `scripts/necro/client/GameSession.lua:423-459`.
- Signature cards: `ProceduralLevel` generator handler (`265`) from source search; `levelGenerate.add` patterns from source search.
- Related pages: [Segments](../game-mechanics/segments.md), [Level completion](../game-mechanics/level-completion.md), [Extra modes](../game-mechanics/extra-modes.md), [Zones](../game-content/zones.md), [Events](../technical-concepts/events.md), [Enumerations](../technical-concepts/enumerations.md).
