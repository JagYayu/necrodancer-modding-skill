---
topic: shrines
title: Shrines
group: game-content
coverage: covered
---
# Shrines

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Shrine entities: `shrine` and helper components, registration, pool weights and selection, level-load placeholders, activation and item-drop events, bundled Synchrony examples. Not covered: the Shriner shop, chests, general item generation. See [items](items.md), [spells](spells.md), [tiles](tiles.md), [zones](zones.md).

## Verified notes

- **Component (docs-declared).** `shrine` has `name`, `inactiveDrop`, `activeDrop`, `active` (false); `name` keys shrine events, the inactive drop is for a random player and the active drop for the interactor (`docs: components/necro.game.data.component.level.ShrineComponents/#comp-shrine`).
- **Registration (source-reviewed; the manual heading is empty).** `commonShrine.registerShrine(name, components)` registers `ShrineOf<CamelName>` with `shrine={name=name}`, storage, `sale`, `interactable`, OBJECT collision, explosive attackability, light, container ping, minimap pixel, sounds and a 50-gold price tag, then merges `components` (`scripts/necro/game/data/object/CommonShrine.lua:14-108`). `registerBuiltInShrine` adds `shrineXMLMapping.id`, texture, drops and hint (`:129-145`).
- **Pools and choice.** `shrinePoolAllZones` / `shrinePoolSingleZone` carry `weight`; `shrinePoolExcludeFromShriner` and `shrinePoolExcludeFromSinglePlayer` remove it from those contexts (`docs: .../ShrineComponents/#comp-shrinePoolAllZones`). `shrineGeneration.choice(args)` takes the documented `ChoiceArguments` (`docs: modules/necro.game.level.ShrineGeneration/#class-ShrineGeneration.ChoiceArguments`). Source: `banMask` defaults to `GENERATE_ITEM_POOL`; the pool is mode-derived; exclusion filters are added for shriner/single-player; a snapshot-loop `seenCounts` and `depletionLimit` go to `entityGeneration.choice` (`ShrineGeneration.lua:14-70`).
- **Level-load replacement.** The `event.levelLoad` `shrines` handler visits `shrinePlaceholder`+`position`, calls `choice({shriner, depletionLimit, default=fallbackType})`, deletes the placeholder and spawns the result at the same x/y (`ShrineGeneration.lua:77-100`). Placeholder fields: `shriner`, `depletionLimit` (0), `fallbackType` (`ShrineOfGlass`) (`scripts/necro/game/data/component/level/LevelGenerationComponents.lua:240-244`). `ProceduralLevel.lua:190-200` sets `shriner=true` at x < -190, y < -190; XML `<shrines>` nodes map ids with `getShrineTypeByID` (`DungeonXMLLoader.lua:282-290`; `XMLMapping.lua:46`).
- **Activation.** `event.objectInteract` handler `activateShrine` (filter `shrine`, order `activate`) requires `not ev.suppressed and not shrine.active`; it sets ev x/y, flash/shake/flyaway, `shrine.active=true`, then fires `event.shrine` by shrine name. If still active it clears storage, resolves `activeDrop` for the interactor and hides the hint when `shrineHintLabelHideAfterActivation` is set (`scripts/necro/game/object/Shrine.lua:235-268`).
- **Events are EnumSelectors.** `enumSelector.new(event.shrine)` and `new(event.shrineGenerateItems)` are at `Shrine.lua:32-33`; the handler key must equal `shrine.name` (e.g. `event.shrine.add("feast", "feast", ...)`, `ShrineOfFeast.lua:47-65`; `docs: events/entity/#event-shrine`, `#event-shrineGenerateItems`, `overview/#filtering`).
- **Items and drops.** A `shrineGenerateItems` handler fills `ev.items` with `shrine.generateItem` (banMask `GENERATE_SHRINE_POOL`, default `ResourceHoardGold`; `Shrine.lua:35-40`). `shrine.getOrGenerateItems(ev,n,queueType)` caches in `entity.itemGenerationQueue.items[queueType][n]`; `shrine.singleChoice(ev,...)` drops one item on a nearby vacant tile (`:158-228`). `resolveShrineContent` tries drop entries in order until one is not banned for `GENERATE_SHRINE_DROP`, last entry as fallback, empty list = random (`:48-61,793-801`). With `itemGeneration.Flag.PREGEN_SHRINES`, the `itemGenerationQueue` spawn handler pre-generates each queue type with interactor nil (`:802-814`); `objectDeath` marks contents seen (`:815-829`).
- **Built-ins and extensions.** Sacrifice/Risk/Chance/Pain/Pace show `shrineActivateOnDeath`, `riskDamage`, a cleared `active`, `bigHit` (damage >= 4) and `paceUser` (`Shrine.lua:487-585,401-456,660-687,709-775,613-649`); Boss/Pain/Uncertainty register only under `gameDLC.isAmplifiedLoaded()` (`CommonShrine.lua:389-470`). Sync Binding shows custom components/weights, Feast a generate handler, Fire `singleChoice` (`mods/Sync/shrine/ShrineOfBinding.lua:25-47`; `ShrineOfFeast.lua:18-93`; `ShrineOfFire.lua:28-98`).
- **Wiki context (wiki-only).** Five shrines per run (four without Amplified), one random floor per zone; the Shriner offers one of three for gold. Item Pools describes the shared chest pool and drop-list walk ([Shrines](https://necrodancer.miraheze.org/wiki/Shrines)).

## How to do it

1. Read `ShrineComponents` and `event.shrine`; trace `Shrine.lua:235-268` and the built-in handler you imitate.
2. Declare `shrine` drops, pool weights and optional hint fields (catalogue: `CommonShrine.lua:147-470`).
3. Top level: `local commonShrine = require "necro.game.data.object.CommonShrine"`, then `commonShrine.registerShrine(name, components)`; imports follow `ShrineOfFeast.lua:1-18`.
4. Dynamic drops: `event.shrineGenerateItems.add(name, name, fn)` fills `ev.items`; `event.shrine.add(name, name, fn)` calls `getOrGenerateItems` and `singleChoice`.
5. Non-standard trigger: set `interactable=false`, `sale=false`, fire from your handler (Fire, Sacrifice). Test in game.

## Minimal example

Source-inferred from `CommonShrine.lua:14-108` and `ShrineOfBinding.lua:33-47`; **not run in the game**. Imports are omitted (take them from `ShrineOfFeast.lua:1-18`).

```lua
-- top-level; NOT run in the game
commonShrine.registerShrine("echo", {
    shrine = { inactiveDrop = { "Food1" }, activeDrop = { "Food2" } },
    shrinePoolAllZones = { weight = 5 },
    shrinePoolSingleZone = { weight = 5 },
    shrineHintLabel = { text = "Example hint" },
    shrineHintLabelHideAfterActivation = {},
})
```

Without generation handlers the drop lists are used as-is; add `event.shrineGenerateItems` / `event.shrine` handlers only for dynamic rolls.

## Pitfalls and review checks

- Activation resolves the active drop only when a handler leaves `active` true; Chance is the built-in that clears it (`Shrine.lua:660-687`).
- The engine does not fill or emit items for you: populate `ev.items` in `shrineGenerateItems`, call `singleChoice` from `event.shrine` (`Shrine.lua:158-228`).
- `ev.interactor` can be nil in pre-generation (`Shrine.lua:802-814`; `ShrineOfFeast.lua:47-56`). Give both pool weights (`ShrineGeneration.lua:16-18,33-39`); gate Amplified content (`CommonShrine.lua:389-470`).

## Open questions

- All findings are docs- or source-reviewed; no game run was made (timing, sound, UI unverified in play).
- The weighting/depletion logic inside `entityGeneration.choice` was not read, so consumption of `seenCounts`, `depletionLimit` and `default` is unverified.
- Wiki run-composition numbers are wiki-only and were not checked against the generator.

## Official-mod examples (v0.14.0 — static source review only)

- **RC registers custom shrines** with `commonShrine.registerShrine` and an inline `normalAnimation` frame/timing definition (`RCSchema.lua:39-75`), along with custom floor tiles via `event.tileSchemaBuild` (`:77-89`). [RC study](../../official-mod-studies/rc.md)

## Sources read

- Docs: `modules/necro.game.level.ShrineGeneration/`; `components/necro.game.data.component.level.ShrineComponents/`; `events/entity/`; `overview/#filtering`; `modules/necro.game.data.object.CommonShrine/`.
- Lua: `scripts/necro/game/level/ShrineGeneration.lua:1-102`; `scripts/necro/game/data/object/CommonShrine.lua:1-472`; `scripts/necro/game/object/Shrine.lua:32-829`; `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:240-244`; `scripts/necro/game/data/level/ProceduralLevel.lua:190-200`; `scripts/necro/game/data/level/DungeonXMLLoader.lua:282-290`; `scripts/necro/game/data/XMLMapping.lua:46`.
- Mods: `mods/Sync/shrine/ShrineOfBinding.lua:25-47`; `ShrineOfFeast.lua:18-93`; `ShrineOfFire.lua:28-98`.
- Wiki: [Shrines](https://necrodancer.miraheze.org/wiki/Shrines).