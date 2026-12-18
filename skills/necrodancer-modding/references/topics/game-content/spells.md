---
topic: spells
title: Spells
group: game-content
coverage: covered
---
# Spells

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Spellcasting (a *spellcast*) and the spell-slot items that trigger it. The page records the `Spell.cast` / `Spell.castAt` entry point, the `event.spellcast` data shape, the fixed `spellInit` and `spellcast` handler orders, the SpellCheck / SpellTargeting / Spellcast component families, and the item-to-spell bridge. Item definitions are covered by [Items](items.md); damage rules by [Damage](../game-mechanics/damage.md); spell-slot items and their cooldowns by [Items](items.md) and the `SpellItemComponents` notes below. Wiki context (wiki-only): spells are reusable activatable items in up to two spell slots; after use they need kills or health (Blood Magic) to recharge ([Spell](https://necrodancer.miraheze.org/wiki/Spell)).

## Verified notes

- **Entry points (docs).** `Spell.castAt(caster, spellType, x, y, direction, params): boolean`, `Spell.cast(caster, spellType, direction, params): boolean`, `Spell.spawn(caster, entityType, x, y, data)` and `Spell.payBloodCost(entity, cost, killerName)` (`docs: modules/necro.game.spell.Spell/`). The docs for `castAt` state that the spell type's prototype is used and no spell entity is spawned. `cast` is the same call at the caster's position.
- **`castAt` flow (source-reviewed, `scripts/necro/game/spell/Spell.lua:102-126`).** `params = params or {}`; `params.entity = ecs.getEntityPrototype(spellType)`; `params.caster`, `x`, `y`; `direction or action.Direction.NONE`; `tiles = {}`, `targetCount = 0` and the `spell = entity` alias. An unknown `spellType` logs `"Invalid spell type: " .. inspect(spellType)` and returns. Then `spellInitSelector.fire(params, spellType)` runs; only if `spellCheck.check(params, spellType)` passes does `spellcastSelector.fire(params, spellType)` run. The return value is `not params.suppressed`.
- **`event.spellcast` fields (docs).** `entity` (the spell prototype), `caster`, `x`, `y`, `direction` (an `Action.Direction`; `NONE` for non-directional spells), `tiles` (`Tile.Coord[]`), `targetCount`, `suppressed`, `target`, `silent`, `item` (the spell item used; `nil` for non-item casts), `multicastCopy`, `redirect` (`SpellRedirect.Redirection`), `attacker` and `spell` (alias of `entity`) (`docs: modules/necro.game.spell.Spell/#event-Spellcast`). Handlers read and mutate this table; no separate spell entity is guaranteed.
- **Fixed selector order.** `spellInitSelector` (`Spell.lua:49-59`): `multicast, direction, chaincast, offset, targeting, useWeaponTiles, targetFiltering, redirection, singleTarget`. `spellcastSelector` (`:60-100`): `recursionLimitEnter, despawnCaster, startBossFight, transform, screenFlashTargets, destroyItems, destroyTraps, convertTiles, destroyWalls, spawnEntity, grantCurrency, convertItems, moveCaster, knockback, inflictDamage, destroyCurrency, destroyEntities, createWalls, inflictEarthquake, destroyWire, shrine, apparition, reveal, aggro, healThreshold, heal, statusEffects, modifySize, teleport, clearObstacles, despawnCasterLate, casterTarget, descent, suppress, sound, graphics, screenFlash, processPendingConversions, recursionLimitLeave`. The same order is documented as the handler table of `event.spellcast` (`docs: events/spell/#event-spellcast`).
- **Targeting components (docs: `components/necro.game.data.component.spell.SpellTargetingComponents/`).** Shape is composed from small components: `spellcastRadial` (`radius 0`, `minDistance 0`), `spellcastLinear` / `spellcastBilinear` (`collisionMask` default `collision.Group.WEAPON_CLEARANCE`, `minDistance 1`, `maxDistance 100`, `singleTarget 0`, `extraSwipeTile false`), `spellcastCone` (`distance 0`), `spellcastRectangular` (`offsetX`, `offsetY`, `width 1`, `height 1`), `spellcastTargetTiles` (`offsets`, rotated like weapon patterns), `spellcastTargetCaster`, `spellcastTargetHome` (`outset 0`), `spellcastSingleTarget` (`attackFlags = attack.Flag.CHARACTER`), `spellcastDirectionalOffset` (`distance 0`), `spellcastGlobal`, `spellcastIgnoreTiles` (`collisionMask 0`) and `spellcastUseWeaponTiles`, which the docs restrict to spells cast through `weaponCastOnAttack`. `excludeFromSpellTargetCount` removes a component's targets from `targetCount`.
- **Checks gate the cast.** `spellCheck` (docs: `components/necro.game.data.component.spell.SpellCheckComponents/`) "fires the spellCheck event"; setting `ev.suppressed` cancels, and the other check components depend on this event. Concrete checks: `spellCheckLimitPerRun` (`limit 1`, `key`), `spellCheckWasVisible`, `spellCheckRevealed`, `spellCheckProvoked`, `spellCheckDescent`, `spellCheckComponent` (`name`, `value`), `spellCheckBossFloor`, `spellCheckSafeLevel`, `spellCheckTileInfo` (`flag`, `value`), `spellCheckHolderCollision` (`mask 0`, `value`), `spellCheckTargetCount` (`attackFlags = attack.Flag.CHARACTER`, `min 0`, `max -1`), `spellCheckEmptySlot` (`slot`), `spellCheckHasItem` (`component`, `value`), `spellCheckStatusEffect` (`name`, `value`), `spellCheckCurrency` (`currencyType "gold"`, `min 0`, `max -1`), `spellCheckHealth` (`min`, `max`), `spellCheckSpawnPrep` ("Specific to the Mommy") and `spellCheckLimitRecursionDepth` (`limit 25`). `event.spellCheck` handler order is `components, flags, targets, items, health, statusEffect, limit, spawnPrep, recursionLimit` (`docs: events/spell/#event-spellCheck`).
- **Damage effect, from source.** `scripts/necro/game/data/spell/Fireball.lua:10-75` builds `spellcastInflictDamage = { damage = ..., type = damage.Flag.mask(damage.Type.MAGIC, damage.Flag.FIRE), useCastDirection = ..., attackFlags = attack.mask(DEFAULT, PROVOKE, ...) }` and pairs it with `spellcastLinear` / `spellcastBilinear` (`minDistance = 1 - offset`, `collisionMask = collision.Type.WALL`) and `spellcastDirectionalOffset`. Its `spellcastUpgradable = { upgradeTypes = { greater = ... } }` is how `Ring of Mana`-style upgrades find the greater variant. The component docs give the `spellcastInflictDamage` defaults: `attackFlags` defaults to `attack.mask(attack.Flag.DEFAULT, attack.Flag.PROVOKE)`, `damage 0`, `type damage.Type.MAGIC`, `silent ...` (`docs: components/necro.game.data.component.spell.SpellcastComponents/#comp-spellcastInflictDamage`).
- **Registering a spell.** `commonSpell.registerSpell(name, components)` (`scripts/necro/game/data/spell/CommonSpell.lua:6-11`) is a thin wrapper around `customEntities.register({ name = name, spellcast = {} }, components)`: it supplies the `spellcast` core component for you. `commonSpell` also exposes the built-in spell factories, e.g. `registerFireball` (`Fireball.lua:118-160` registers `SpellcastFireball`, `SpellcastFireballGreater`, `SpellcastFireballInfernal`, `Dragon`, `Lute`, `DeathMetal`, `Trap`). Docs: `docs: modules/necro.game.data.spell.CommonSpell/`.
- **`Spell.spawn` (source, `Spell.lua:132-197`).** Requires `ecs.typeHasComponent(entityType, "gameObject")` or logs `"Invalid entity type: %s"`. Sets `attributes.spawnable = { caster = caster.id }`, inherits the caster's team, propagates `caster.target`, copies activation, honours `data.skipCasterPosition`, uses `data.attemptOffsets` (default `{{0,0}}`), tests `collision.check(x, y, data.collisionMask)`, calls `object.spawn(entityType, x, y, attributes)`, registers the spawn-cap parent and returns the entity. `payBloodCost` (`:199-208`) inflicts `damage.Type.BLOOD` with `silentHitVoice = true` and the supplied `killerName` or `"Blood Magic"`.
- **Item to spell bridge.** `itemCastOnUse` is documented as "Casts a spell when this item is activated" with fields `spell` (string) and `direction` (const int, 0) (`docs: components/necro.game.data.component.spell.CastComponents/#comp-itemCastOnUse`). For `itemSlot.name == "spell"` items, `CommonSpellItem` automatically fills it: `name:match("spell_([^_]*)")` → `"Spellcast" .. capitalizeFirst(spellName)` (or a `spellTypes` override such as `bomb → spell = "SpellcastMagicBomb"`); it also adds `spellCooldownKills`, `spellBloodMagic` (`damage = ceil(cooldown / 10)`), `spellReusable`, `itemHUDCooldown` and `itemScreenFlash` (`CommonSpellItem.lua:1-78`). Scroll items in `entitySchemaLoadItem` (`:79-99`) get their cast the same way and add `spellUpgrade = { upgradeType = "greater" }` unless `flags.useGreater == false`.
- **Spell-item components are not spell components.** `SpellItemComponents` covers the item-side state: `spellCooldownKills` (`cooldown 10`, `remainingKills 0`; only `SPELL_COOLDOWN`-credited kills count), `spellCooldownTime` (`cooldown 10`, `remainingTurns 0`), `itemHUDCooldown` (`opacity .5`), `spellBloodMagic` (`damage 1`, `killerName "Blood Magic"`), `itemScreenFlash`, `itemIncreaseKillSpellCooldownRate` (`multiplier 1`), `spellUpgrade` (`upgradeType ""`), `itemUpgradeSpellCasts`, `itemUpgradeSlotSpellCasts` (`slots {}`, `upgradeType ""`), `itemUpgradeReusableSpellCasts` and `spellReusable` (`docs: components/necro.game.data.component.item.SpellItemComponents/`). `event.spellItemActivate`'s documented order is `upgrade, killCooldown, timeCooldown, direction, externalUpgrade, voice, cast, bloodMagic, sprite, soulLink` (`docs: events/spell/#event-spellItemActivate`).
- **Working mod example.** `mods/Coldsteel/ColdsteelSpell.lua:109-200` registers `Coldsteel_SpellcastResonance` with `spellcastRadial`, `spellcastDestroyWalls`, `spellcastConvertTiles`, `spellcastUpgradable`, then registers a `template.item()` with `itemCastOnUse = { spell = "Coldsteel_SpellcastResonance" }`, `spellReusable = {}`, `itemHUDCooldown = {}` and `data = { slot = "bomb", ... }`. A second spell `Coldsteel_SpellcastHealFan` pairs `spellcastRadial` + `spellcastSingleTarget` + `spellcastHeal = { health = 2, invincibility = 1 }`.

## How to do it

1. Register the spell once, during mod setup, with `commonSpell.registerSpell("MyMod_SpellcastPulse", components)` (`CommonSpell.lua:6-11`). The `spellcast` core component is added by the wrapper. Optionally add `spellcastUpgradable`.
2. Compose the target shape and effect from the SpellTargeting and Spellcast components (for example `spellcastRadial` + `spellcastInflictDamage`). Add `spellCheck*` components if visibility, target count, health or other gates should block the cast.
3. Give it a caster. Either make a `template.item()` with `data = { slot = "bomb" }` and `itemCastOnUse = { spell = "MyMod_SpellcastPulse" }`, or for a `spell`-slot item follow the `spell_<name>` naming so `CommonSpellItem` derives `itemCastOnUse` for you. For scripted casts call `Spell.cast(caster, "MyMod_SpellcastPulse", direction, params)` from a handler.
4. Read params in your `event.spellcast` handler (`ev.caster`, `ev.x`/`ev.y`, `ev.tiles`, `ev.item`) rather than looking for a spell entity. To suppress a whole cast set `ev.suppressed` from a `spellCheck` handler.
5. Test with a spawned `item` and a controlled cast in the console; no game run is recorded for this page. Check the log for `"Invalid spell type"` or `"Invalid entity type"` (`Spell.lua:102-126`, `:132-197`).

## Minimal example

Field names are from the docs and the built-in registrations; this exact combination was not run in the game.

```lua
local commonSpell = require "necro.game.data.spell.CommonSpell"
local customEntities = require "necro.game.data.CustomEntities"

commonSpell.registerSpell("MyMod_SpellcastPulse", {
  spellcastRadial = { radius = 1 },
  spellcastInflictDamage = { damage = 1 },
})

customEntities.extend({
  template = customEntities.template.item(),
  name = "PulseBomb",
  data = { slot = "bomb" },
  components = {
    friendlyName = { name = "Pulse Bomb" },
    itemCastOnUse = { spell = "MyMod_SpellcastPulse" },
    spellReusable = {},
    sprite = { texture = "mods/MyMod/gfx/pulse_bomb.png", width = 24, height = 24 },
  },
})
```

## Pitfalls and review checks

- **`spellInit` runs before the check.** Targeters and offsets (`Spell.lua:49-59`) fire even if a `spellCheck` later suppresses the cast; do not treat targeting side effects as "the spell happened". Branch on the boolean returned by `castAt` or on `ev.suppressed`.
- **`direction` defaults to `Action.Direction.NONE`** (`Spell.lua:102-126`). Directional components need a real direction; `Spell.cast` supplies whatever you pass, and `Spell.castAt` lets you cast at an arbitrary tile.
- **A spell is a prototype, not a spawned entity.** The docs for `Spell.castAt` say only the prototype is used; write results through `event.spellcast` params or spawn a `gameObject`-bearing entity with `Spell.spawn` (`Spell.lua:132-197`) if you need one.
- **`Spell.spawn` is strict.** A missing `gameObject` component logs `"Invalid entity type: %s"`. Check `collisionMask` (`data.collisionMask`) and `attemptOffsets` (`data.attemptOffsets`, default `{{0,0}}`) before blaming the sprites.
- **`spellcastUseWeaponTiles` only works through `weaponCastOnAttack`** (docs). Do not use it for a normal `itemCastOnUse` cast.
- **Do not put `spellCooldownKills` / `spellBloodMagic` on the spell.** They belong to the item and only `SPELL_COOLDOWN`-credited kills advance the kill cooldown (`SpellItemComponents` docs). Spell-item and spellcast components have different owners.
- **Spell-slot name coupling.** A `spell`-slot item's `itemCastOnUse` is overwritten by the `entitySchemaLoadSlotItem` handler from `name:match("spell_([^_]*)")`; name it outside that pattern and the derived `SpellcastX` is probably wrong. Use a `template.item()` + explicit `spell` override or use `data.slot = "bomb"` as Coldsteel does.
- **Recursion is guarded.** `spellCheckLimitRecursionDepth` defaults to 25 and the selector opens with `recursionLimitEnter` and closes with `recursionLimitLeave` (`Spell.lua:60-100`); recursive spell handlers should not bypass that path.
- **`spellBloodMagic` damage** is `ceil(cooldown / 10)` only for the `commonSpellItem` path; explicit `spellBloodMagic.damage` values win. Do not describe it as a percentage.
- This page's minimal example has not been run; the Coldsteel and Fireball reference implementations are the only source-tested evidence.

## Open questions

- The full field set of `spellcastInflictDamage` (titles such as `silent` were only partly visible in the docs excerpt) and which targeting components a damage component requires to reach a `tile`: not settled; inspect `components/necro.game.data.component.spell.SpellcastComponents/#comp-spellcastInflictDamage` in full.
- `spellcastRedirectable`, `spellcastCone`, `spellcastRectangular` and the redirect handlers (`spellRedirect`, `spellTeleportFilter`, `spellTransmute`) were only read as docs summaries; their interaction is unverified.
- Whether an item with `itemCastOnUse` but no `spellCooldown*` / `itemHUDCooldown` components is usable and how it renders: not tested.
- Whether a custom spell needs the `Spellcast` name prefix beyond the auto-derived `SpellcastX` convention: `commonSpell.registerSpell` accepts the name given; only the item-naming path was read.

## Official-mod examples (v0.14.0 — static source review only)

- **Placeholder-spell indirection (HyperRando).** Registers 25 `commonSpell.registerSpell('HyperSpell'..i, {HyperRando_spellcastRandom={index=i}, ...})` types; at `event.spellcast` order `spawnEntity` it picks a random target from `ecs.getEntityTypesWithComponents{'spellcast'}` (excluding its own placeholders) and calls `spell.cast` inside `pcall`. This avoids hand-writing one entity per effect. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `docs: modules/necro.game.spell.Spell/`; `docs: events/spell/` (`event.spellcast`, `event.spellCheck`, `event.spellItemActivate`); `docs: components/necro.game.data.component.spell.SpellCheckComponents/`; `docs: components/necro.game.data.component.spell.SpellTargetingComponents/`; `docs: components/necro.game.data.component.spell.SpellcastComponents/#comp-spellcastInflictDamage`; `docs: components/necro.game.data.component.spell.CastComponents/#comp-itemCastOnUse`; `docs: components/necro.game.data.component.item.SpellItemComponents/`; `docs: modules/necro.game.data.spell.CommonSpell/`.
- Lua: `scripts/necro/game/spell/Spell.lua:49-126, 132-208`; `scripts/necro/game/data/spell/CommonSpell.lua:6-11`; `scripts/necro/game/data/spell/Fireball.lua:10-160`; `scripts/necro/game/data/item/CommonSpellItem.lua:1-99`; `mods/Coldsteel/ColdsteelSpell.lua:109-200`.
- Wiki: `Spell` (wiki-only context, https://necrodancer.miraheze.org/wiki/Spell).
- Game log / observation: none for this page.
