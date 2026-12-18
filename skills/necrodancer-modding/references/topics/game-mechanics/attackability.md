---
topic: attackability
title: Attackability
group: game-mechanics
coverage: covered
---
# Attackability

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How the game decides whether an entity can be hit by a particular attack: the `attackable` component, `Attack.Flag` masks and `Attack.FlagGroup`, the computed `currentFlags`, `Attack.isAttackable`, target lookup helpers, and the point where `Attack.perform` becomes an innate attack. Damage amounts and health are on [Damage](../game-mechanics/damage.md); team friendship is on [Teams](../game-mechanics/teams.md).

## Verified notes

- **Flag vocabulary (docs-declared).** `Attack.Flag` values: `NONE 0`, `DEFAULT 1`, `CHARACTER 2`, `PROVOKE 4`, `PHASING 8`, `EXPLOSIVE 16`, `UNDEAD 32`, `TRAP 64`, `KICK 128`, `EARTHQUAKE 256`, `PAIN 512`, `PLAYER_CONTROLLED 1024`, `IGNORE_TEAM 1073741824`, `ALL -1`. `Attack.FlagGroup.SPELL` is `DEFAULT | PHASING | PROVOKE` (13) (`scripts/necro/game/character/Attack.lua:38-58`; `docs: modules/necro.game.character.Attack/#enum-Flag`). The docs describe `DEFAULT` as the usual adjacent-target mask for characters and crates, `CHARACTER` as the weapon-attack range check, `PHASING` for the Dagger of Phasing and phased ghosts/sleeping mimics, `EXPLOSIVE` for explosive collateral, and `PLAYER_CONTROLLED` as a computed bit. `IGNORE_TEAM` is special: the docs say it must never be set in an attackability field.
- **The predicate (source-reviewed).** `attack.isAttackable(attacker, target, flags)` defaults `flags` to `attack.Flag.DEFAULT` and returns true only when all three hold: `target.attackable` exists; `bitAnd(flags, target.attackable.currentFlags) ~= 0`; and either `bitAnd(flags, flagIgnoreTeam) ~= 0` or `team.isHostile(attacker, target)` (`Attack.lua:64-68`). Passing `IGNORE_TEAM` in the `flags` argument is the supported use; storing it on the target's `attackable.flags` is what the docs forbid (`docs: modules/necro.game.character.Attack/#enum-Flag`).
- **`attackable` component (docs).** `currentFlags` is a computed, protected field: the docs say do not modify it directly and use an `objectUpdateAttackability` handler. `flags` is const, default `attack.mask(CHARACTER, DEFAULT)` = 3 in the source (`docs: components/necro.game.data.component.character.AttackComponents/#comp-attackable`; `AttackComponents` source). Its contract is a mask, not a boolean.
- **Update passes.** `attack.updateAttackability(entity)` fires `objectUpdateAttackability` with `{flags = 0}` and returns the event (`Attack.lua:72-76`). Built-in handlers: `initializeFlags` (order `initialize`) copies `attackable.flags` into `ev.flags`; `playerControlled` (order `controllable`) adds `PLAYER_CONTROLLED` when `controllable.playerID ~= 0`; `applyEffectiveFlags` (order `finalize`) writes `entity.attackable.currentFlags = ev.flags` (`Attack.lua:466-485`). `attack.applyAttackabilityComponent(ev, component)` composes `bitOr(bitAnd(ev.flags, bitNot(component.remove)), component.add)` — mask components carry `remove` and `add` Attack.Flag masks (`Attack.lua:78-80`).
- **Event order (docs-declared).** `event.objectUpdateAttackability` lists handlers from `initialize`, `stasis`, `provokable`, `gigantism`, `freeze`, `grab`, `item`, `descent`, `boss` (including shield/trap protections), `controllable` (`playerControlled`, `playerControlledDad`), to `finalize` (quirks and `applyEffectiveFlags`) (`docs: events/object/#event-objectUpdateAttackability`).
- **Recompute is event-driven, not automatic.** `initializeAttackableFlags` runs on `objectSpawn` when `currentFlags == 0` (`Attack.lua:447-454`); `objectPostConvert` and `objectControllerChanged` also call the update (`Attack.lua:455-465`). Other triggers were found by grep in Freeze, Descent, Provokable, Grab, SizeModifier, Stasis, Frankensteinway and ProtectiveItem (`Freeze.lua:92,101`; `Descent.lua:321,465`; `Provokable.lua:279`; `Grab.lua:253,259`; `SizeModifier.lua:121,148`; `Stasis.lua:34`; `ProtectiveItem.lua:42,48`). After your own code changes the `attackable.flags` value or the components that feed these handlers, call `attack.updateAttackability(entity)` again.
- **Target lookup.** `getAttackableEntitiesOnTile(attacker, x, y, flags)` returns an empty table when there is no attackable at the tile; with several candidates it returns a filtered list, but with exactly one it can return the shared `objectMap` table rather than a copy (`Attack.lua:84-110`). `firstAttackableEntityOnTile` and `hasAttackableEntitiesOnTile` are the cheap single-result helpers (`Attack.lua:112-134`). The default `flags` is again `DEFAULT`. Do not mutate the returned table.
- **From directional action to attack.** `Attack.perform(entity, direction)` fires `objectCheckAttack`; if a handler set `ev.result`, it fires `performAttack` and returns `ev.result.actionResult or action.Result.ATTACK` (`Attack.lua:140-152`). The `objectDirection` handler `performWeaponAttack` (order `weaponAttack`) calls it when no earlier result exists (`Attack.lua:214-218`). An innate move-attack is selected on `objectCheckMove`: `checkInnateAttack` (order `attackCheck`) applies only when `ev.result == nil` and `move.Flag.check(ev.moveType, HANDLE_ATTACK)`; on a hit it sets `ev.result = ATTACK`, exposes `ev.targets` and rewrites `ev.x`/`ev.y` to the attacked tile (`Attack.lua:318-336`).
- **`performInnateAttackAt`.** This is the documented entry point for a scripted innate hit: `performInnateAttackAt(attacker, x, y, options)` gathers targets with `getAttackableEntitiesOnTile` unless `options.targets` is supplied, emits a swipe unless `options.noSwipe`, and then for each victim calls `damage.inflict` with `damage = attacker.innateAttack.damage * (options.damageMultiplier or 1)`, the attack's `type` and `knockback`. It returns whether any target was damaged (`Attack.lua:378-412`). `performInnateAttack` (victim variant) handles multi-tile facing and is the older convenience (`Attack.lua:416-435`). Docs recommend `performInnateAttackAt` (`docs: modules/necro.game.character.Attack/#func-performInnateAttackAt`).
- **Innate data is on the attacker.** `innateAttack` fields include `damage 0`, `type` (physical), `knockback 0`, `flags` and `swipe`; flags describe which target mask the innate attack applies to (`docs: components/necro.game.data.component.character.AttackComponents/#comp-innateAttack`). The attackability filter is separate from the damage type table.

## How to do it

1. Add or tune `attackable` on an entity. Change static permissions with a `remove`/`add` component, not by editing `currentFlags`: register `event.objectUpdateAttackability.add('myModId', {filter = 'myModMarker', order = 'finalize'}, function(ev) Attack.applyAttackabilityComponent(ev, {remove = Attack.Flag.DEFAULT}) end)`, then call `Attack.updateAttackability(entity)`. The custom `myModMarker` component in this sketch is yours; the call, field names and filter names are the measured API shape.
2. Test a would-be hit with `Attack.isAttackable(attacker, target, Attack.Flag.CHARACTER)` before applying effects, or get candidates with `Attack.getAttackableEntitiesOnTile(attacker, x, y)` and iterate over a copy.
3. Trigger a scripted attack with `Attack.performInnateAttackAt(entity, x, y, {targets = targets})`; leave `targets` unset to use the built-in target filter. This path still goes through the [Damage](../game-mechanics/damage.md) event chain and can be suppressed.
4. For a weapon-style hit from a custom action, decide whether you need `Attack.perform` (fires `checkAttack` and supports weapon handlers) or the innate helper; the docs and source treat them as separate entry points.

## Minimal example

```lua
local Attack = require "necro.game.character.Attack"

-- Source-inferred shape, not run in-game.
if target.attackable and Attack.isAttackable(attacker, target, Attack.Flag.CHARACTER) then
    local targets = Attack.getAttackableEntitiesOnTile(attacker, target.position.x, target.position.y)
    -- Keep the list only if you need to inspect it; otherwise reuse getAttackableEntitiesOnTile directly.
    Attack.performInnateAttackAt(attacker, target.position.x, target.position.y, {targets = targets})
end
```

## Pitfalls and review checks

- `currentFlags` starts at 0 and is only populated by the update pass. Reading it before spawn initialisation is a false answer; `isAttackable` on an entity without `attackable` is always false.
- `isAttackable` requires team hostility in addition to the bit overlap. A same-team target fails even with `Attack.Flag.ALL`; only the special `IGNORE_TEAM` argument bypasses that test, and it must not become part of the target's own flags. [Teams](../game-mechanics/teams.md) explains why `NONE` is hostile to everyone.
- Setting `attackable.flags` directly does not refresh `currentFlags`; call `updateAttackability`. A handler that runs before `initializeFlags` sees zeros and one that runs after `finalize` is too late to affect the result.
- Built-in handlers can add or remove bits (`Freeze`, `Grab`, `SizeModifier`, shields). A mod's handler order is the whole security question for a custom immunity; inspect `ev.flags` rather than trusting a cached value.
- `getAttackableEntitiesOnTile` may hand back the map's internal table. Mutating it (for example `table.remove`) corrupts lookup state.
- Innate attack selection needs the `HANDLE_ATTACK` bit on the move type; a move call made with default flags cannot reach the attack branch. `Move.Type.NORMAL` includes it; the raw API default 0 does not.
- The attack result is `Action.Result.ATTACK`, not a move result. See the truthiness warning in [Movement](../game-mechanics/movement.md).

## Open questions

- The bodies of most per-component flag handlers (shield, trap, boss and quirk removals) were not read here; only their event names and order are from the docs. Do not infer the exact removal mask of a specific protection without showing its component page.
- No game run was performed; statements are docs-declared or source-reviewed.
- Same-order tie-breaking between a custom handler and a built-in handler registered at that order is not established by this reading; choose a distinct existing slot (for example `boss` before `controllable`) when order matters.

## Official-mod examples (v0.14.0 — static source review only)

- **Prototype repair (HyperRando).** After merging enemy traits, `fairAndBalanced` ORs `attack.Flag.DEFAULT` into `attackable.flags` using the engine's flag helpers, makes crush traps shield-breaking, clears some untouched conversion/immune paths and limits retaliation. This is a mod-maintained invariant checklist, not a guaranteed safe formula. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Docs: `modules/necro.game.character.Attack/` (`#enum-Flag`, `#enum-FlagGroup`, `#func-isAttackable`, `#func-perform`, `#func-performInnateAttackAt`); `components/necro.game.data.component.character.AttackComponents/#comp-attackable`, `#comp-innateAttack`; `events/object/#event-objectUpdateAttackability`.
- Source: `scripts/necro/game/character/Attack.lua:1-487` (read in full for the relevant functions); `scripts/necro/game/character/AttackComponents`; `scripts/necro/game/character/Freeze.lua:92,101`, `Descent.lua:321,465`, `Provokable.lua:279`, `Grab.lua:253,259`, `SizeModifier.lua:121,148`, `Stasis.lua:34`, `ProtectiveItem.lua:42,48` (grep for updateAttackability triggers).
- Wiki: no specific page used; the mechanics are API-surface facts. See wiki Damage, https://necrodancer.miraheze.org/wiki/Damage for gameplay framing.
- Related: [Damage](../game-mechanics/damage.md), [Teams](../game-mechanics/teams.md), [Movement](../game-mechanics/movement.md), [Topic index](../../topic-index.md).
