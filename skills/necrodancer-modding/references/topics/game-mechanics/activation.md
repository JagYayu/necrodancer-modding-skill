---
topic: activation
title: Activation
group: game-mechanics
coverage: covered
---
# Activation

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How an entity gets permission to act in a turn: the `activation` turn stage in `Activation.lua` that sets `gameObject.active`, the `alwaysActive` and `copyActivation` components, the activator chain, and the later `actability` stage in `Actability.lua` that turns activation plus `aggro` and `activationRange` into `character.canAct`. This is turn permission, not movement or AI planning.

## Verified notes

- **Two different booleans.** `gameObject.active` (docs default true) means 'acting this turn'; the docs describe players setting it through input and other entities copying it, usually from the nearest player (`docs: components/necro.game.data.component.core.CoreComponents/#comp-gameObject`). `character.canAct` is the later gate consulted by action code; it starts from activation but can still be cleared by `aggro`, freeze, stun and similar handlers.
- **The activation selector order (source-reviewed).** `Activation.lua:8-26` runs, in order: hasActed, preActivatePlayers, preActivateDads, reprioritizeFriendlyFire, globalActivation, activatorReset, activatorCaster, activatorTarget, activatorNearestPlayer, copyActivation, alwaysActive, activation, boss, actionDelay, defaultActability, clearFields. It is registered on `event.turn` with order `activation` (`Activation.lua:31`); `Turn.lua:18-42` places that stage before pending traps/delays and before `playerActions`/AI actions. So all of this happens once per turn, not per frame.
- **Players reset first.** `resetHasActed` sets `character.hasActed = false` for every character (`Activation.lua:32-38`). `preActivatePlayers` (`Player.lua:272-297`) first sets every player entity's `gameObject.active = false` and resets `ev.actionQueue = {}`; for each queued entry it resolves `player.getPlayerEntity(entry.playerID)`. A tangible player with the `ACTIVATE_OBJECT` ability flag becomes `active = true` and sets `ev.isPlayerTurn = true`; with `ACTION_QUEUE` the entry is copied with its resolved entity into `ev.actionQueue`.
- **Global activation picks the fastest tangible player.** `globalActivation` finds the lowest `rhythm.getEffectiveSpeed(playerID)` among tangible players (or the `ignoreRhythmSpeed` value 30) and copies that player's `active` into `ev.globalActivation`; ties OR the value (`Activation.lua:39-54`).
- **Activator resolution, in order.** `activatorReset` zeroes `copyActivation.activator` on every copy entity and builds transient `isPlayer` (tangible) and `isActive` tables (`Activation.lua:55-74`). `activatorCaster` assigns a player caster when the entity has both `copyActivationFromCaster` and `copyActivation` and is `spawnable` (`75-85`). `activatorTarget` uses `target.entity` when that is a player (`86-95`). `activatorNearestPlayer` fills any remaining zero activator from `targeting.getNearestPlayer(x, y)` (`96-107`). Then `copyActivation` sets `entity.gameObject.active = isActive[entity.copyActivation.activator] or false` (`108-114`), and `alwaysActive` sets active to true (`115-121`).
- **Default actability.** `defaultActability` copies `gameObject.active` into `character.canAct` for all characters, then sets `canAct = true` for every `ev.actionQueue` entry that has a character (`Activation.lua:122-134`). `clearFields` nils the transient tables (`135-137`).
- **The second gate: `actability`.** `Actability.lua`'s selector order is `captiveAudience`, `fear`, `aggro`, `freeze`, `stun`, `preBossFreeze` (`Actability.lua:9-16`). Its `aggro` handler applies only to entities with both `character` and `aggro`: `character.canAct = character.canAct and (entity.aggro.active or isInRange(entity))`, where `isInRange` is `targeting.squareDistance(entity) <= activationRange.radius^2` (`Actability.lua:39-54`). An entity with `aggro` but no `activationRange` therefore depends on `aggro.active` alone.
- **`activationRange` (docs).** Radius default 3, an inclusive maximum L2 (squared) distance from the entity's target (`docs: components/necro.game.data.component.character.ActivationComponents/#comp-activationRange`). At level load it is adjusted: the default is 3, or 5 when Synchrony is loaded and `runState.get('darknessShrineActive')` is true; an entity's radius is rewritten only when it is exactly 3, using `radiusTable[tileInfo.tileset] or defaultRange` where Zone2 = 5, Zone3Cold = 7, Zone3Hot = 7 (`Actability.lua:62-77`).
- **Aggro and related components (docs).** `aggro.active` defaults false; the docs say non-player entities with aggro act only when aggroed or within activation range. `aggroOnReveal` is the most common trigger; others include `aggroOnMove`, `aggroOnSecretRoomSpawn`, `aggroSetBeatDelay` (decrements `beatDelay.counter` when aggroed) and `deaggroOnUnconfuse` (`docs: components/necro.game.data.component.character.ActivationComponents/#comp-aggro`, `#comp-aggroOnReveal`, and neighbours).
- **More activation switches.** `alwaysActive` is 'active every turn regardless of player input'. `copyActivation` copies a player's activation, by default the nearest; its `activator` field defaults to 0 and is recomputed every turn. `copyActivationFromCaster` requires both `copyActivation` and `spawnable`; `copyActivationFromBoss` copies a boss's activation (`docs: components/necro.game.data.component.character.ActivationComponents/#comp-alwaysActive`, `#comp-copyActivation`, `#comp-copyActivationFromCaster`, `#comp-copyActivationFromBoss`).
- **Gameplay framing (wiki).** The wiki's Aggro and Activation article describes monsters acting when aggroed or within their activation radius, says aggro persists except under confusion, and says aggro triggers when a monster's tile is both revealed and illuminated; it lists activation radius by zone (Zone1 3, Zone2 5, Zone3 7, Zone4 3, Zone5 3 and special cases) (`wiki: Aggro and Activation`, https://necrodancer.miraheze.org/wiki/Aggro_and_Activation). The source-level `activationRange` rewrite above is the authoritative per-tileset detail.
- **No docs module page.** The docs type index has no `necro.game.character.Activation` module page; this page's claims about `Activation.lua` and `Actability.lua` are source-reviewed. Components and `event.turn` are documented.

## How to do it

1. For an always-acting enemy add `alwaysActive = {}` to its entity definition; for a minion that should follow a player's turn use `copyActivation = {}` (optionally `copyActivationFromCaster` with `copyActivation`). Change `activationRange.radius` in the entity definition rather than writing `gameObject.active`.
2. To compute custom permission, register on `event.updateActivation.add('myModId', 'alwaysActive', fn)` (an existing order slot) and set `ev.entity.gameObject.active` for your entities; or add an `event.updateActability` handler with order `aggro` and inspect `character.canAct`. Existing order placement decides whether the built-in `alwaysActive` already set the flag.
3. To react after the built-in gates, use a later `actability` order (`stun`, `preBossFreeze`), remembering the filter should include both `character` and `aggro` if you want the normal movement gate.
4. Do not cache `ev.isPlayer`, `ev.isActive`, or an entity's `copyActivation.activator` across turns: they are reset or replaced at the start of each activation pass.

## Minimal example

```lua
-- Source-inferred shape, not run in-game.
local Activation = require "necro.game.character.Activation" -- module has no docs page

-- Read-only checks inside a turn handler:
local isMyTurn = entity.gameObject.active
local mayAct = entity.character and entity.character.canAct

-- Schema-style additions on a custom enemy:
-- alwaysActive = {}
-- copyActivation = {}
-- activationRange = { radius = 4 }
```

## Pitfalls and review checks

- `gameObject.active` is not the final answer. `character.canAct` is set from it, then cut by `aggro` range and by freeze/stun/turn gates. Check the flag that matches the code path you are guarding (AI selection versus action execution).
- There is no 'activation' work per frame; the values are produced by the `activation` stage of the turn. A handler that reads them at another time sees last turn's result.
- All players are made inactive before input is processed. A tiny wrapper that sets `active` for a player after `preActivatePlayers` can be overwritten later by `copyActivation`/`alwaysActive` if it runs at an earlier order.
- `copyActivation.activator` is rewritten to 0 and re-resolved each turn (caster -> target -> nearest player). Holding a reference to the previous turn's activator is wrong.
- `alwaysActive` sets `active` but does not bypass `actability` gates such as `aggro` or `stun`; an alwaysActive entity may still fail `canAct`.
- `activationRange` only matters where the `aggro` handler runs (character + aggro). Its documented default is a starting value; `levelLoad` can rewrite exactly-3 radii by tileset and darkness-shrine state.
- `globalActivation` only inspects tangible players. An intangible player's turn does not drive global-activation consumers.

## Open questions

- The exact AI action consumer of `ev.globalActivation` and the action-decoding code that uses `character.canAct` were not read; only the producers and the documented flag meaning are given.
- The wiki's zone table was not checked against every tileset constant; only the source `radiusTable` entries for Zone2/Zone3 were recorded here.
- No game run was performed; claims are docs-declared or source-reviewed.

## Sources read

- Docs: `components/necro.game.data.component.character.ActivationComponents/` (`#comp-aggro`, `#comp-aggroOnReveal`, `#comp-activationRange`, `#comp-alwaysActive`, `#comp-copyActivation`, `#comp-copyActivationFromCaster`, `#comp-copyActivationFromBoss`, `#comp-aggroOnMove`, `#comp-aggroSetBeatDelay`, `#comp-deaggroOnUnconfuse`); `components/necro.game.data.component.core.CoreComponents/#comp-gameObject`.
- Source: `scripts/necro/game/character/Activation.lua:1-137`; `scripts/necro/game/character/Actability.lua:1-78`; `scripts/necro/game/character/Player.lua:272-297`; `scripts/necro/cycles/Turn.lua:18-90`; `scripts/necro/game/enemy/Aggro.lua` (grep of `aggroOnReveal`).
- Wiki: Aggro and Activation, https://necrodancer.miraheze.org/wiki/Aggro_and_Activation.
- Related: [Visibility](../game-mechanics/visibility.md), [Lighting](../game-mechanics/lighting.md), [Tangibility](../game-mechanics/tangibility.md).
