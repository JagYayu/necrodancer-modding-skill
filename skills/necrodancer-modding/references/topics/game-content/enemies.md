---
topic: enemies
title: Enemies
group: game-content
coverage: covered
---
# Enemies

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Enemy prototypes: `customEntities.template.enemy()` and the ordered `event.entitySchemaLoadEnemy` chain, the `CommonEnemy.*` helper table, the `ai` component / `AI.Type` move model, enemy-pool and substitution markers, and the named-enemy override hook. Boss fights and the `boss` component family are on [Bosses](bosses.md); the mechanical sides are [Movement](../game-mechanics/movement.md), [Activation](../game-mechanics/activation.md), [Damage](../game-mechanics/damage.md), [Level generation](../game-mechanics/level-generation.md) and [Kill credit](../game-mechanics/kill-credit.md). Wiki context, wiki-only: monsters act after the player and before traps, and many have palette-swapped variants with more health and damage ([Monsters](https://necrodancer.miraheze.org/wiki/Monsters)).

## Verified notes

- **Enemy load chain.** `enemyLoadSelector` in `scripts/necro/game/data/EntityGenerator.lua:9-26` runs `randomizer, common, graphics, bestiary, animation, stats, tweens, visualExtents, ai, sounds, overrides, namedOverrides, enemyPools, mystery, upgrades, postProcess`; `generateEnemy` is `:184-190`. `customEntities.template.enemy(xmlName, xmlType)` returns `{typeName = "enemy", generator = entityGenerator.generateEnemy, xmlGetter = gameXML.getEnemyData, xmlArg1 = xmlName, xmlArg2 = xmlType or 1}` (`scripts/necro/game/data/CustomEntities.lua:20-28`). Docs: `events/entitySchema/#event-entitySchemaLoadEnemy` and `#event-entitySchemaLoadNamedEnemy`.
- **Named enemy hooks use the lowercase XML name.** `event.entitySchemaLoadNamedEnemy` is an enum selector: `namedEnemyLoadSelector = enumSelector.new(event.entitySchemaLoadNamedEnemy)` (`scripts/necro/game/data/enemy/CommonEnemy.lua:26`). Registrations read: `"bat"` and `"bat_miniboss"` (`scripts/necro/game/data/enemy/Bat.lua:41-48`), `"skeleton"`, `"armoredskeleton"`, `"skeletonknight"` (`CrystalSkeleton.lua:61-63`), `"dragon"` (`Dragon.lua:131`), `"minotaur"` (`Minotaur.lua:7`), `"trapchest"` and `"fakewall"` (`Mimic.lua:8, 72`). The `enemyPools` handler itself is one of the `entitySchemaLoadEnemy` handlers.
- **CommonEnemy helper list (docs-declared).** `CommonEnemy` exposes `miniboss`, `floating` ("unaffected by tile effects, earthquake, and traps"), `stageDancer`, `massive`, `ignoreLiquids`, `phasing`, `itemUser`, `dropsOnDeath`, `beheadable` ("transform into a headless skeleton at 1 heart"), `directionalShield`, `armoredSkeletonShield`, `grabber`, `trampler`, `charger`, `hidden` ("unattackable until a player gets close"), `mimic`, `cratelike`, `immovable` ("cannot move, even from knockback or fear; can still be teleported"), `zombieFrames`, `mage`, `noActivationRadius`, `boss(entity, bossType)`, `lightSource`, `burrowing`, `spirit`, `defaultComponents` and `basicComponents(entity, x, y, z)` (`docs: modules/necro.game.data.enemy.CommonEnemy/`). The module's own `commonEnemyComponents` table begins at `CommonEnemy.lua:27` and supplies the shared enemy defaults (team `team.Id.ENEMY`, `enemy`, `aggro`, `activationRange`, `spawnInvincibility`, `unrevealedDamageImmunity`, collision mask etc.); the exact set is the `common` load handler's business.
- **AI is data, one component.** `ai` has `active` (true), `id` (an `AI.Type`, default `IDLE`), a `directions` table giving the preferred order, and `collision` (default `collision.Group.WEAPON_CLEARANCE`) (`docs: components/necro.game.data.component.character.AIComponents/`; docs page `docs: modules/necro.game.enemy.ai.AI/`). Related components: `aiOverride` (`id`, `active`), `aiAttackWhenPossible`, `aiBasicSeek.vertical` ("Required for AI type SEEK_BIASED"), `aiFlyingSeek`, `aiPattern` (`moves`, `index`; "Required for AI type PATTERN"), `aiPatternInitialIndex`, `aiTeamCollision`, `fearable`, `fearableDigStrength`, `charmable` (legacy; "see Sync_charmable"), `chargeTarget.maxDistance` and `aiMoveOnFallbackCollision` ("specific to bats"). `AI.Type` values: `IDLE 0, LINEAR 1, PATTERN 2, RANDOM 3, FLEE 4, SEEK 5, SEEK_LAZY 6, SEEK_BIASED 7, CLONE 8, GO_HOME 9, LIQUID_SEEK 10, FLEE_DIGGING 11`; values 12-21 are boss-specific `DB_PHASE1, SEEK_L2, Sync_Mannequin, CONDUCTOR_PHASE2, CR_PHASE1, DM_PHASE4, PAWN, LUTE_BODY, LUTE_HEAD, ND2_PHASE2`.
- **AI helpers (docs).** `AI.getChargeDirection(entity, maxDistance, usePrevPos, directions, mask)`, `AI.getCollisionMask(entity)`, `AI.tryMoves(entity, moves, mask, fallbackMask)`, `AI.getAction(entity, target)`, `AI.classic` maps and `AI.orthogonals` / `AI.diagonals` / `AI.allDirections` (`docs: modules/necro.game.enemy.ai.AI/`). `AI.Type.PATTERN` is a repeating movement sequence that advances only on a successful move; the `aiPattern` component is its data.
- **Pool membership is a name-keyed registration, not a field on your prototype.** `EnemyPools` fills `enemyMap[enemy]` in `registerPool(component, tileset, enemies)` with `{component, tileset, order, subOrder}` (`scripts/necro/game/data/enemy/EnemyPools.lua:90-101`; pools such as `enemyPoolZone1` at `:103-112`). Then `event.entitySchemaLoadEnemy`'s `enemyPools` handler (`:676-719`) looks up `enemyMap[ev.entity.name]`; only on a hit does it add `trainable`, set `ev.entity[entry.component] = {}`, add `enemyPoolNormal`, `enemySubstitutable`, the `enemyCullableByInnatePeace` / `enemyCullableByPeaceRing` flags, the Aria/Tempo substitutions and the `minionMap` components (`:594-674`). Consequence, source-inferred: a mod-prefixed enemy name is not in `enemyMap`, so its pool / substitution markers must be declared in `components` (for example `enemyPoolZone1 = {}`, a "marker component" per `docs: components/necro.game.data.component.level.LevelGenerationComponents/#comp-enemyPoolZone1`).
- **Substitution is a separate opt-in.** `EnemySubstitutions.Type`: `SHRINE_WAR 1, ITEM_PEACE 2, DOWNGRADE_BATS 3, NO_BLADEMASTERS 4, ARIA 5, TEMPO 6, Sync_NO_ORCS 7`; functions `pickUpgrade(objectType, upgradeType)`, `add(entity, substitutionType, target)` ("must be called at schema load time, typically within event.entitySchemaLoadEnemy"), `apply(enemyType)` and `applyButSkipPeace` (`docs: modules/necro.game.system.EnemySubstitutions/`). `scripts/necro/game/level/LevelEntityLoader.lua:84-108` builds the per-floor substitution list from prototypes having `enemy`, `enemySubstitutable` and the `enemyPoolZone<zone>` component (falling back to `enemy`), shuffles via `rng.Channel.ENEMY_UPGRADES` and takes the `traitSubstituteSomeEnemies.zoneRatios[level.zone]` ratio. `event.levelLoad`'s `enemyBans` handler (`:110-130`) then deletes creature types listed in any `enemyBans.types` from the player's initial character prototypes; `enemyBans` docs: "Deletes all occurences of the given enemy types from all floors" (`docs: components/necro.game.data.component.level.LevelGenerationComponents/#comp-enemyBans`).
- **Custom-enemy exemplar.** `mods/NecroEdit/object/Reflector.lua:8-78` calls `customEntities.extend` with `template = customEntities.template.enemy()`, a `sprite`, `positionalSprite`, `rowOrder`, `friendlyName`, `attackable` flags, `directionalAnimation`, `editorCategoryCrate`, and a `modifier` that calls `commonEnemy.cratelike(entity, nil, "urn")`. This shows the runner pattern: data-only components plus a modifier for the CommonEnemy helper.

## How to do it

1. `customEntities.extend({ template = customEntities.template.enemy(), name = "Sentinel", components = { ... } })`. A bare `name` is auto-prefixed (`MyMod_Sentinel`); passing an existing XML enemy as `template.enemy("skeleton")` inherits its fields.
2. Minimum components to check in the docs: `friendlyName.name`, `sprite` (`texture`, `width`, `height`), hit points, and `ai = { id = ... }`. Add `aiAttackWhenPossible` or the other AI components as needed; `aiBasicSeek.vertical` is required for `SEEK_BIASED` and `aiPattern` for `PATTERN` (docs).
3. Because your prefixed name is not in `enemyMap` (`EnemyPools.lua:676-719`), add the pool markers you want yourself (e.g. `enemyPoolZone1 = {}`) and `enemySubstitutable = {}` if the Aria/Tempo substitution pass should see it. Verify with the `LevelEntityLoader` filter above.
4. For a named tweak of a built-in enemy, register on `event.entitySchemaLoadNamedEnemy` with its lowercase XML name: `event.entitySchemaLoadNamedEnemy.add("MyMod_batTweak", "bat", function(ev) ... end)`. The handler receives the schema-load context whose `ev.entity` is being built.
5. Re-read field names from docs, then run a floor from the debug console. No enemy run is recorded for this page.

## Minimal example

Source-derived from the load chain and component docs; not run in the game.

```lua
local customEntities = require "necro.game.data.CustomEntities"
local AI = require "necro.game.enemy.ai.AI"

customEntities.extend({
  template = customEntities.template.enemy(),
  name = "Sentinel",
  components = {
    friendlyName = { name = "Sentinel" },
    sprite = { texture = "mods/MyMod/gfx/sentinel.png", width = 16, height = 16 },
    health = { health = 2, maxHealth = 2 },
    ai = { id = AI.Type.SEEK },
    enemyPoolZone1 = {},
    enemySubstitutable = {},
  },
})
```

## Pitfalls and review checks

- **A mod-prefixed enemy is not in `enemyMap`.** Pool, trainable and substitution metadata are only added by the name lookup in `EnemyPools.lua:676-719`. Missing `enemyPoolZone1` etc. means no pool membership; the code will not tell you unless you compare the resulting prototype.
- **The named hook spelling is the lowercase XML name**, e.g. `"bat"` / `"bat_miniboss"`, not a display name. The event name is `entitySchemaLoadNamedEnemy`, not `LoadMonster`.
- **`PATTERN` needs `aiPattern`** and `SEEK_BIASED` needs `aiBasicSeek.vertical` (docs); a missing required component leaves the enemy idle or on the default fallback, not a useful error.
- **`ai.directions` is ordered preference**, not a set; `aiOverride` exists to change the type/active state, not to replace movement.
- **`AI.Type` 12-21 are boss-specific** values (DB/CONDUCTOR/CR/DM/PAWN/LUTE/ND2). Prefer the generic 0-11 types for a new regular enemy.
- **`enemyBans` is global deletion by type** (`LevelEntityLoader.lua:110-130`) and `enemySubstitutable` alone does nothing without the zone pool component (`:84-108`).
- **Substitution registration must happen at schema load** inside `event.entitySchemaLoadEnemy` (docs for `EnemySubstitutions.add`); calling `add` later misses the level-load pass.
- The `commonEnemy.boss` helper and the `boss` component family are for [Bosses](bosses.md); do not mix them into a regular enemy.
- No game run for this page; all non-doc statements are source-reviewed or marked inferred.

## Open questions

- Which code actually consumes `enemyPoolZone1` into a normal floor's spawn table (beyond the substitution filter read here): not traced; look at `LevelGeneration`/`LevelEntityLoader` callers.
- Whether adding `enemyPoolZone1` and `enemySubstitutable` by hand is sufficient for a custom enemy to appear in ordinary rooms: source-inferred only, unverified in a run.
- The exact `aiPattern.moves` element shape (points, directions, nested steps) and `aiBasicSeek` behaviour: docs fields known, value encoding not read.
- Whether `enemyCullableByInnatePeace` / `enemyCullableByPeaceRing` must also be copied by hand for custom enemies: yes by the same map lookup, but the cull pass was not read.

## Official-mod examples (v0.14.0 — static source review only)

- **Prototype hybridization (HyperRando).** After the post hook resets RNG to the entity name, it saves `ev.entity/entities/data`, copies with `utils.fastCopy`, and fires only `event.entitySchemaLoadNamedEnemy.fire(tempEv, targetType)` on a synthetic `ev`; then restores the original `ev` and merges copies back with their original name. Recursion guards and post-merge repair (`addMissingComponents` / `fairAndBalanced` / `fixErrors`) follow. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `docs: modules/necro.game.data.enemy.CommonEnemy/`; `docs: modules/necro.game.enemy.ai.AI/`; `docs: components/necro.game.data.component.character.AIComponents/`; `docs: components/necro.game.data.component.level.LevelGenerationComponents/#comp-enemyPoolZone1`, `#comp-enemyBans`; `docs: modules/necro.game.system.EnemySubstitutions/`; `docs: events/entitySchema/#event-entitySchemaLoadEnemy`, `#event-entitySchemaLoadNamedEnemy`.
- Lua: `scripts/necro/game/data/EntityGenerator.lua:9-26, 184-190`; `scripts/necro/game/data/CustomEntities.lua:20-28`; `scripts/necro/game/data/enemy/CommonEnemy.lua:26-27`; `scripts/necro/game/data/enemy/Bat.lua:41-48`; `CrystalSkeleton.lua:61-63`; `Dragon.lua:131`; `Minotaur.lua:7`; `Mimic.lua:8, 72`; `scripts/necro/game/data/enemy/EnemyPools.lua:90-112, 594-719`; `scripts/necro/game/level/LevelEntityLoader.lua:84-130`; `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:134-145`; `mods/NecroEdit/object/Reflector.lua:8-78`.
- Wiki: `Monsters` (wiki-only, https://necrodancer.miraheze.org/wiki/Monsters).
- Game log / observation: none for this page.
