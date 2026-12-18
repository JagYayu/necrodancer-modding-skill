---
topic: bosses
title: Bosses
group: game-content
coverage: covered
---
# Bosses

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Boss floors and boss fights: the `Boss.Type` sequence and `BossLevel` options, the `boss` / `bossFighter` / `preBossFreeze` components, the exact order of the `bossFightStart` / `bossFightEnd` / `bossSummon` / `nextPhase` events, the `Boss` module's summon helpers, and the parts of the boss component family that are boss-specific. Enemy prototypes, AI and pools are on [Enemies](enemies.md); the surrounding floors are [Level generation](../game-mechanics/level-generation.md) and [Level completion](../game-mechanics/level-completion.md). Wiki context (wiki-only): a boss is a special monster whose fight occupies an entire floor, and the fight starts when the player steps into the arena ([Bosses](https://necrodancer.miraheze.org/wiki/Bosses)).

## Verified notes

- **Boss.Type (docs enum).** `docs: modules/necro.game.level.Boss/#enum-Type` lists `NONE 0, KING_CONGA 1, DEATH_METAL 2, DEEP_BLUES 3, CORAL_RIFF 4, DEAD_RINGER 5, NECRODANCER 6, NECRODANCER_2 7, GOLDEN_LUTE 8, FORTISSIMOLE 9, FRANKENSTEINWAY 10, CONDUCTOR 11`. Source builds it with `enum.sequence` and a `bossEntry(id, bossName, data)` helper (`scripts/necro/game/level/Boss.lua:63-69`) that fills `introSound = "announce" .. bossName` and `splashScreen = "ext/gui/bosscreen_" .. (data.splashScreen or lower(bossName)) .. ".png"` and a default entity name. Per-entry data at `:71+` includes `DEATH_METAL` `entity = "Deathmetal"`, `victoryClearance = false`; `DEEP_BLUES` `entity = "King"`; `DEAD_RINGER` `goldDrops = 0`, `story = true`, `yOff = 1`; `NECRODANCER` `entity = "Necrodancer"`, `final = true`, `story = true`, `wallType = "BossWallNecrodancer"`, `yOff = 1`. `Boss` module functions: `startFight`, `isFinalBoss`, `prepareEnemy(entity, caster)`, `summon(objectType, x, y, attributes, caster)`, `summonNearby(params)`, `getNearestBoss(x, y)`, `isPreBossFreezeActive`, `isPending`, `isDead`, `isFlawless`, `setFlawless`, `removePillars` and `getTopBorderY` (`docs: modules/necro.game.level.Boss/`).
- **Boss floor options.** `LevelGenerator.Options.Boss` has `boss` (`Boss.Type`), `depth` (int, default 1), `zone` (default 1), `floor` (default 4) and `extraSize` (default 0); `BossLevel.getName(options)` is the naming helper (`docs: modules/necro.game.data.level.BossLevel/`). This is the data a boss-floor generator receives; the boss type chosen there is what `currentLevel.getBossType()` later reports to the fight-start event.
- **What a boss entity needs.** `boss` is `{ const integer type = 0, bool defeated = false }`: "Marks this entity as a boss. Boss fights end when all boss entities are dead." (`docs: components/necro.game.data.component.character.BossComponents/#comp-boss`). `bossFighter` is "Makes boss fights start when this entity moves inside the boss room." (`docs: .../#comp-bossFighter`). `preBossFreeze` (`active false`) "Prevents this entity from acting until the boss fight starts" (`...#comp-preBossFreeze`).
- **Fight trigger (source-reviewed, `Boss.lua:349-401`).** `shouldStartFight()` is true when any entity with `bossFighter` has `position.y < doorY` (`:349-357`). `boss.startFight()` only proceeds while `bossPending`; it reads `bossData()`, sets `bossFlawless` from `gameSession.getCurrentMode().bossFlawlesses and not data.final`, clears `bossPending` and fires `bossFightStartSelector` with `{ boss = currentLevel.getBossType(), data = data }` (`:359-371`). It is invoked from `event.turn.add("startBossFight", "bossFight")` (`:377-381`) and from the `spellcast` handler `{ filter = "spellcastStartBossFight", order = "startBossFight" }` (`:382-385`, so a spellcast that crosses the door can start the fight too). While `bossPending`, the `event.turn` `preBossFreeze` handler sets `gameObject.active = false` and `character.canAct = false` (decrementing `confusable`) for entities carrying `preBossFreeze` (`:386-401`).
- **Boss helpers (`:438-477`).** `boss.prepareEnemy(entity, caster)` fires `bossSummonSelector` with `{ entity = entity, caster = caster }` keyed by `entity.name`. `boss.summon(objectType, x, y, attributes, caster)` is `object.spawn(enemySubstitutions.apply(objectType), x, y, ...)` followed by `prepareEnemy`. `boss.summonNearby(params)` picks vacant tiles via `collision.getVacantTiles(params.target or casterTarget or caster, params.minDistance or 3.5, params.maxDistance or 4.5, params.radius or 3, params.noAlign, params.mask)`, chooses from `params.types` with `rng.choice(types, caster)`, uses the caster's team, creates each through `boss.summon` and applies the spawn cap.
- **Event order for a boss floor (docs).** `event.bossFloorEnter` includes `congaLine`, `createPreBossBarrier`, `deletePillars`, `fallbackLute`, `frankensteinway`, `luteItemReplacements`, `necroDancers`, `pauseSpeedrunTimer`, `playIntroSound`, `prepareEnemies`, `setGoldDropLimit` and `splashScreen` handlers (`docs: events/boss/#event-bossFloorEnter`); `event.bossFloorUnfreeze` exists too. `event.bossFightStart` handler order: `teleportPlayers` (`teleportPlayers`, `updateDadCollision`, `Sync_teleportPossessedEntities`, `Sync_teleportCharmedEntities`), `moveSpawn`, `closeTheDoors`, `killStartingRoomBosses`, `deleteStartingRoomEntities`, `revealAll`, `sound`, `screenShake`, `camera`. `event.bossFightEnd`: `clearHazards`, `createExitRoom`, `fixExitRoom`, `flawlessChests`, `revealLevel`, `gold`, `currency`, `deleteEnemies`, `flyaway`, `sound`, `screenFlash`, `screenShake`, `camera`. `event.bossSummon`: `spawnLight`, `aggro`, `currencyDrop`, `killCredit` (with `disableSoulCredit`, `killCredit`), `spawnable`, `preBossFreeze` (`docs: events/boss/#event-bossFightStart`, `#event-bossFightEnd`, `#event-bossSummon`).
- **The boss component family is partly boss-specific.** Read from `docs: components/necro.game.data.component.character.BossComponents/` (108 headings): `bossDeleteEnemiesOnDeath`, `bossAdd`, `provokeOnAddsDeath` (`active false`, `delay 0`), `voiceBossFightStart`, `teleportOnBossFightStart`, `despawnOnBossFightStart`, `despawnOnBossFightEnd`, `depsawnOnBossFightPacifistEnd` (spelling as in docs), `bossLight`, `multiPhase` (`phaseCount 2`, `phase 1`), `phaseSpawn` (`types {}`, `minDistance 2`, `maxDistance 5`, `radius 4`), `phaseSpriteChange` (`frameX 0`, `maxPhase 4`), `soundPhaseChange`, `shieldReflectDamage` and `electrifyGround`. Many entries are labelled "Specific to <boss>" and are not generic helpers; check the component text before reusing one.
- **`multiPhase` is declared generic but wired only in Frankensteinway in this snapshot.** The docs text says a lethal hit advances `phase` and is "handled by the nextPhase event" (`BossComponents` above; `event.nextPhase` order is `refillHealth, boss (fswSarcos, fswTriggers), selectDestination, teleport, spawn, sound`, `docs: events/boss/#event-nextPhase`). A dump-wide search for `multiPhase` has 13 hits: `BossComponents.lua:383`, `scripts/necro/game/data/enemy/bosses/Frankensteinway.lua` (nextPhase selector at `:272`, `objectTakeDamage` filter at `:281-290`, an `objectEarthquake` handler at `:296-307`, the `event.nextPhase` handlers at `:309-448`, `phaseSpriteChange` at `:459-463`) and `ObjectEvents.lua:595`. The `nextPhase` handler list itself contains `fsw*` handlers. **Inference:** attaching `multiPhase` to a new boss does not by itself register a lethal-hit handler; a custom phased boss must add its own `nextPhase` firing or reuse the Frankensteinway pattern.
- **Boss-event glossary.** The remaining boss docs event pages are `event.conductorSpell`, `event.conductorSpellTell` and `event.goldenLutePhase` (`docs: events/boss/`); their handlers are listed there.

## How to do it

1. Identity: choose an existing `Boss.Type` value (it selects the boss-floor handler set and the boss-specific event data) or, for a boss floor, configure `LevelGenerator.Options.Boss`: `boss`, `depth`, `zone`, `floor`, `extraSize` (`docs: modules/necro.game.data.level.BossLevel/`).
2. Entity: `customEntities.template.enemy(...)` with `boss = { type = boss.Type.<NAME> }` plus `bossFighter = {}`. Add `preBossFreeze = {}` only if the entity should wait (inactive, `canAct = false`) until the fight starts. Add a `bossAdd = {}`-style marker on summoned adds (`bossAdd` has no effect alone; see `provokeOnAddsDeath` in the docs).
3. On fight start, let the ordered `bossFightStart` handlers teleport players, close doors, reveal and play sounds; do not duplicate them in your own handler unless you disable-and-replace one. On fight end, custom objects that should disappear need one of `despawnOnBossFightEnd` / `bossDeleteEnemiesOnDeath`.
4. Add support creatures with `boss.summonNearby({ types = { "MyMod_Add" }, caster = caster })` from an event handler with a `caster` entity (`Boss.lua:453-477`); this applies `enemySubstitutions.apply`, defaults the ring to `minDistance 3.5` / `maxDistance 4.5` / `radius 3`, and fires `bossSummon` through `prepareEnemy` (`:438-451`).
5. For more than one phase, attach `multiPhase` but also register your own `nextPhase`-firing logic and `nextPhase` handlers (see the caveat above); do not rely on the bare component.
6. Test from a real boss floor (or the debug console flow); no boss run is recorded for this page.

## Minimal example

Source-derived component setup only; it was not run. The `bossFighter` / `boss` / `preBossFreeze` fields are from the docs pages cited above.

```lua
local customEntities = require "necro.game.data.CustomEntities"
local boss = require "necro.game.level.Boss"

customEntities.extend({
  template = customEntities.template.enemy("skeleton"),
  name = "BoneWarden",
  components = {
    friendlyName = { name = "Bone Warden" },
    boss = { type = boss.Type.KING_CONGA },
    bossFighter = {},
    preBossFreeze = {},
  },
})
```

This only makes the prototype a boss that can trigger the existing boss-fight flow. Placing it on a boss floor, or delivering `types` to `boss.summonNearby`, is a separate step this page did not verify.

## Pitfalls and review checks

- **`bossFighter` starts the fight; `boss` only marks the boss.** The trigger is the `bossFighter` + `position.y < doorY` test (`Boss.lua:349-357`), not the presence of a `boss` component. A boss prototype without `bossFighter` never starts a fight this way.
- **`boss.startFight()` does nothing when `bossPending` is false** (`Boss.lua:359-371`). It is not a generic "start now" API; the turn/spellcast listeners above are the supported entry points.
- **`preBossFreeze` is applied by a turn handler while pending** (`:386-401`): `gameObject.active = false` and `character.canAct = false`. Do not freeze entities that need to act in the hallway.
- **Fight end is a `boss` test** ("all boss entities are dead", docs). Summoned entities need `bossAdd` (`"no effect on its own") rather than a second `boss` if they should not keep the fight alive, and `bossDeleteEnemiesOnDeath` to clean them up.
- **`multiPhase` is not generic.** The only nextPhase wiring found is Frankensteinway's (`Frankensteinway.lua:281-307`); attaching the component alone is not enough (see Verified notes).
- **Many BossComponents are special-cases** marked "Specific to ..." in the docs. Copy only components whose description is general; the `fsw` handler names in `nextPhase` belong to that fight.
- **`summonNearby` has non-obvious defaults.** Min 3.5, max 4.5, radius 3 tiles, no alignment requirement unless `noAlign` is passed; it uses `params.target`, else the caster target, else the caster (`Boss.lua:453-477`).
- **Type-scoped side effects.** `bossEntry` bakes per-type splash screens and `introSound` (`Boss.lua:63-69`); reusing a `Boss.Type` also reuses that floor's `bossFloorEnter` handlers.
- **No game run or log for a boss change exists in this workspace.** Everything above is docs-declared or source-reviewed; the `multiPhase` point is an inference from a dump-wide name search.

## Open questions

- Whether appending a new `Boss.Type` value at runtime is supported, or whether a custom boss must reuse an existing type and boss-floor handler set: not tested.
- Which code decides `bossPending` and `currentLevel.getBossType()` from `LevelGenerator.Options.Boss`: not read beyond the usages in `Boss.lua`.
- Where the fight-end condition is checked (`boss.isDead` callers) and how `bossFlawless` is awarded: not read.
- Whether `bossFloorEnter` handlers can be cleanly reused/replaced for a custom boss floor: unverified.
- A reliable generic multi-phase pattern: the Frankensteinway handlers were read as names and line ranges only; its `nextPhase` body was not fully reviewed.

## Official-mod examples (v0.14.0 — static source review only)

- **Boss liveness / anti-softlock (HyperRando).** Tracks boss and miniboss IDs per level, repairs liveness/tangibility, unlocks stairs when lists empty, and escalates: after >50 qualifying global-activation turns disable shields, after >100 kill remaining bosses. It also registers state for randomized boss fight ends. Treat numbers as the mod's own heuristics, not general rules. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `docs: modules/necro.game.level.Boss/`; `docs: modules/necro.game.data.level.BossLevel/`; `docs: events/boss/` (`event.bossFightStart`, `#event.bossFightEnd`, `#event.bossFloorEnter`, `#event.bossFloorUnfreeze`, `#event.bossSummon`, `#event.nextPhase`,...); `docs: components/necro.game.data.component.character.BossComponents/` (`comp-boss`, `#comp-bossFighter`, `#comp-preBossFreeze`, `#comp-multiPhase`,...).
- Lua: `scripts/necro/game/level/Boss.lua:63-69, 71+, 349-401, 438-477`; `scripts/necro/game/data/enemy/bosses/Frankensteinway.lua:272, 281-307, 309-448, 459-463`; `scripts/necro/game/object/ObjectEvents.lua:595`.
- Wiki: `Bosses` (wiki-only, https://necrodancer.miraheze.org/wiki/Bosses).
- Game log / observation: none for this page.
