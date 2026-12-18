---
topic: damage
title: Damage
group: game-mechanics
coverage: covered
---
# Damage

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

This page covers the health-damage pipeline: `Damage.inflict` and its `Damage.Parameters`, the typed flag masks, the `objectDealDamage` -> `objectTakeDamage` event chain, health reduction, invincibility gates and knockback. Death handling beyond the damage event is on [Kill credit](../game-mechanics/kill-credit.md); movement of the push is on [Movement](../game-mechanics/movement.md).

## Verified notes

- **Entry point (docs-declared).** `Damage.inflict(parameters)` returns a boolean: false when the damage event was suppressed (`docs: modules/necro.game.system.Damage/#func-inflict`). `Damage.Parameters` fields are `victim` (required Entity), `attacker` (Entity, credited if fatal), `entity` (alias for attacker), `type` (default `Damage.Type.PHYSICAL`), `damage` (integer), `direction` (optional `Action.Direction`), `knockback` (integer tiles), `weapon` (optional Entity), `silentHit`, `silentHitVoice`, `killerName` (overrides the 'Killed by' text) and the deprecated `penetration` (`docs: modules/necro.game.system.Damage/#class-Damage.Parameters`).
- **Event construction (source-reviewed).** The event starts with `entity = parameters.entity or parameters.attacker`, the same value in `attacker`, `victim`, `damage = parameters.damage or 0`, `type = parameters.type or damage.Type.PHYSICAL`, `direction = parameters.direction or Action.Direction.NONE`, `knockback = parameters.knockback or 0`, plus weapon, silence, killer-name and knockback-suppression fields (`scripts/necro/game/system/Damage.lua:68-82`). A legacy `penetration` value is warned about and folded into `type` as `bit.bor(ev.type, bit.lshift(1, penetration) - 1)` (`Damage.lua:84-88`); the docs mark `Damage.Penetration` deprecated (`docs: modules/necro.game.system.Damage/#enum-Penetration`).
- **Two phases, two entities.** `isParryable` is set when the type has the `PARRYABLE` flag and `team.isHostile(attacker, victim)` is true (`Damage.lua:90`). A nil victim produces a warning and returns (`Damage.lua:92-96`). With no attacker (`ev.entity` nil) the event is fired directly on the victim as `objectTakeDamage`; otherwise `objectDealDamage` is fired on the attacker and the built-in `applyDamageToTarget` handler (order `applyDamage`) retargets the event to the victim, fires `objectTakeDamage` and restores the entity field (`Damage.lua:98-105`, `173-183`). `inflict` returns `not ev.suppressed` (`Damage.lua:107`).
- **Flags.** `Damage.Flag` is an `enum.bitmask` (`Damage.lua:21-40`). Docs values: `BYPASS_ARMOR 1`, `BYPASS_INVINCIBILITY 2`, `BYPASS_DEATH_TRIGGERS 4`, `STRENGTH_BASED 8`, `EXPLOSIVE 16`, `PARRYABLE 32`, `SELF_DAMAGE 64`, `IGNORE_GRABBED 128`, `TRAP 256`, `TERRAIN 512`, `VOICE_SQUISH 1024`, `GOLDEN_LUTE 2048`, `EARTHQUAKE 4096`, `IGNORE_SHEEP 8192`, `BYPASS_IMMUNITY 16384`, `ELECTRIC 32768`, `FIRE 65536`, `NO_CREDIT 131072` (`docs: modules/necro.game.system.Damage/#enum-Flag`).
- **Types are flag compositions (source-reviewed).** Docs values: `SPECIAL 0`, `PHYSICAL 40`, `PIERCING 1`, `PHASING 3`, `EXPLOSIVE 65680`, `BLOOD 67`, `SELF_DAMAGE 65`, `SELF_DESTRUCT 16455`, `MAGIC 128`, `INDIRECT 32`, `TRAP 256`, `SQUISHY 1024`, `EARTHQUAKE 4103` (`docs: modules/necro.game.system.Damage/#enum-Type`). The source builds them from flags: `PHASING = BYPASS_ARMOR | BYPASS_INVINCIBILITY`, `PHYSICAL = STRENGTH_BASED | PARRYABLE`, `EXPLOSIVE = EXPLOSIVE | IGNORE_GRABBED | FIRE`, `BLOOD = SELF_DAMAGE | PHASING`, `SELF_DAMAGE = BLOOD` without `BYPASS_INVINCIBILITY`, and `SELF_DESTRUCT = BLOOD | BYPASS_DEATH_TRIGGERS | BYPASS_IMMUNITY` (`Damage.lua:48-66`). Checking a single Flag on a Type is therefore bitwise, not equality.
- **Order is fixed.** `objectDealDamage` runs (abridged) baseMultiplier, saveBase, baseIncrease, finalMultiplier, suppressPreBoss, penetration, wireModifier, knockback, freeze, sound, target, forward, replacementEffects, applyDamage, additionalEffects, damageCountdown, screenShake, statistics. `objectTakeDamage` runs over fifty slots: friendlyFire, immunity, conditionalInvincibility, suppressTypedEarly, parry, invincibility, grantInvincibility, setKnockback, suppressTypedLate, barrier, several suppress slots, increase, shields, armor, amplify, freeze, vulnerability, thaws, provoke, deathProtection, health, cursedHealth, grooveChain, revive, castOnLethalHit, noCredit, soulLink, death, statistics, ..., knockback, reflect, tween (`scripts/necro/game/object/ObjectEvents.lua:495-589`). Mod handlers should pick an existing order deliberately.
- **Built-in suppression points.** `explosiveDamageOverride` replaces damage with `explosive.damage`, while `explosiveSafety` suppresses when the target is not hostile to the attacker (`Damage.lua:128-144`). `damageTypeImmunity` suppresses when the type intersects its `requiredFlags` (`Damage.lua:145-153`). `applyDescentImmunity`, pending respawn and despawned targets are suppressed at later slots (`Damage.lua:184-210`). The docs note that a handler setting `ev.suppressed = true` should also zero `ev.damage` (`docs: events/object/#event-objectTakeDamage`).
- **Health accounting.** `reduceHealth` (order `health`) takes `remainingDamage = ev.remainingDamage or ev.damage`, stores `ev.remainingDamage = max(0, remainingDamage - health)`, subtracts from `health` with a floor of 0, and sets `ev.survived = ev.survived or health > 0` (`Damage.lua:212-221`). The same shape runs for `cursedHealth` (`229-234`). Overkill is therefore recorded in `remainingDamage`, and a second `health` source can consume it. `saveBaseDamage` stores `ev.baseDamage` at the `saveBase` slot (`Damage.lua:154-158`).
- **Invincibility gates.** A live `invincibility` suppresses unless the type has `BYPASS_INVINCIBILITY`; `spawnInvincibility.active` suppresses unless `BYPASS_IMMUNITY` (`scripts/necro/game/character/Invincibility.lua:25-42`). `invincibilityOnHit.turns` defaults to 2; damage that is reduced to zero still grants invincibility frames, and the wiki states the two-beat interval after non-phasing damage (`docs: components/necro.game.data.component.character.HealthComponents/#comp-invincibilityOnHit`; wiki Damage, https://necrodancer.miraheze.org/wiki/Damage). Unrevealed targets can take zero damage through `unrevealedDamageImmunity` unless the attacker has `bypassUnrevealedDamageImmunity` (`Invincibility.lua:43-53`).
- **Death happens inside `objectTakeDamage`.** The `checkDeath` handler (filter `killable`, order `death`) fires `object.die{entity=ev.entity, killer=ev.killer or ev.attacker, killerName=ev.killerName, damageType=ev.type, silent=ev.silentHit, attacker=ev.attacker, weapon=ev.weapon}` only when the event is not suppressed and `not ev.survived` (`scripts/necro/game/character/Kill.lua:61-76`). `object.die` defaults `damageType` and `credit` to 0 and despawns with the `death` event (`scripts/necro/game/object/Object.lua:119-124`).
- **Knockback entry point.** `Damage.knockback(entity, direction, distance, moveType, beatDelay)` fires `objectKnockback` with `direction or 0`, `distance or 1`, a move type defaulting to `entity.knockbackable.moveType` or `Move.Type.KNOCKBACK`, and `beatDelay or 0` (`Damage.lua:320-327`). Its handlers include once-per-frame limiting (`329-338`), inhibition while frozen (`339-349`), deferral during `turn.Progress.PLAYER_ACTIONS` for `knockbackableDeferred` (`351-373`, re-checking the entity is still at `args.x`/`args.y`), the actual `move.direction` (`374-381`) and beat-delay handling capped at `beatDelay.interval` (`382-403`).
- **Who gets knocked back.** `setKnockback` raises `ev.knockback` to `knockbackable.minimumDistance` when larger (`Damage.lua:306-311`). The `applyKnockback` handler (filter `knockbackable`) runs when `ev.knockback > 0`, the victim `ev.survived`, and either `ev.knockbackSuppressed == nil` with `not ev.suppressed`, or `ev.knockbackSuppressed == false` (`Damage.lua:404-413`). The `knockbackable` doc fields include `minimumDistance 0`, `beatDelay 1` and `moveType Move.Type.KNOCKBACK` (`docs: components/necro.game.data.component.character.AttackComponents/`; the component may also move the entity even when the hit is suppressed — the source condition governs).
- **Base damage query.** `Damage.getBaseDamage(entity)` fires `computeDamage` with `{damage = 0}` and returns `ev.damage` (`Damage.lua:110-118`); its built-in handlers derive the value from `innateAttack.damage` and the held weapon (`Damage.lua:436-456`). Use it to preview what an entity would deal, not to apply damage.

## How to do it

1. Call `Damage.inflict{victim = victim, attacker = attacker, damage = n, type = Damage.Type.PHYSICAL, direction = dir, knockback = k}`. Leave `attacker` nil for environment damage. To bypass a gate, combine the specific flag with the type, for example `bit.bor(Damage.Type.PHYSICAL, Damage.Flag.BYPASS_ARMOR)`.
2. To alter damage before health is applied, use `event.objectTakeDamage.add(id, {filter = ..., order = ...}, fn)` and inspect `ev.damage`, `ev.type`, `ev.attacker`, `ev.direction`, `ev.knockback`. To react to the inflictor's side use `event.objectDealDamage`. Cancel with both `ev.suppressed = true` and `ev.damage = 0`.
3. Before inflicting custom damage, read the type table rather than assuming: `check(ev.type, Damage.Flag.BYPASS_ARMOR)` tests one bit. `Damage.Flag.NO_CREDIT` is consumed at the `noCredit` slot (`Kill.lua:53-60`).
4. To force a push on a hit, set `knockback` in the inflict call and ensure the victim has a `knockbackable` component; use `Damage.knockback` directly for scripted pushes.

## Minimal example

```lua
local Damage = require "necro.game.system.Damage"
local Action = require "necro.game.system.Action"

-- Source-inferred shape, not run in-game.
local wasApplied = Damage.inflict{
    attacker = attacker,
    victim = target,
    damage = 2,
    type = Damage.Type.PHYSICAL,
    direction = Action.Direction.RIGHT,
    knockback = 1,
}
if not wasApplied then
    -- suppressed (invincible, immune, already dead, ...)
end

-- Read-only preview of the entity's base outgoing damage.
local base = Damage.getBaseDamage(attacker)
```

## Pitfalls and review checks

- `Damage.inflict` returns 'was not suppressed'; it does not report whether health actually dropped. Invincibility, immunity, shields, `ev.survived` and a zero amount all produce a truthy return with no health change.
- `Damage.Type` values are flag unions. Write `bit.band(ev.type, Damage.Flag.FIRE) ~= 0` (or the library's flag helper); equality tests miss compound types.
- Setting `ev.suppressed = true` without zeroing `ev.damage` violates the docs' expectation; later handlers may still read a non-zero amount even though `reduceHealth` skipped it.
- `objectDealDamage` is on the attacker, `objectTakeDamage` on the victim. Choosing the wrong event or filter silently misses the hit. `applyDamageToTarget` restores `ev.entity` after the inner event, so handlers cannot leave it retargeted.
- Death fires inside `objectTakeDamage` at the `death` order slot, not after it. `BYPASS_DEATH_TRIGGERS` is checked later by the kill-event trigger.
- `damage = 0` is allowed (`or 0`) but not the same as `nil`; `parameters.type` defaults to `PHYSICAL`, never to 0. Passing `penetration` still runs only after a deprecation warning.
- Knockback is skipped for a lethal hit (the handler requires `ev.survived`). A `knockbackSuppressed = false` overrides the normal suppression test only by the exact source condition above; do not generalize it without a test.

## Open questions

- Shield, armour, parry and barrier handler bodies were not read in full; their slot names are listed but exact numbers per component are not asserted here. Docs per-component pages remain the reference.
- No game run was performed. All statements are docs-declared or source-reviewed; the exact in-game stack of handlers attached to a given entity depends on its components.
- Whether `invincibilityOnHit` uses turns or beats in every character mode is stated by the docs (turns default 2) and the wiki's 'two beats' wording; the two were not reconciled against a running game here.

## Official-mod examples (v0.14.0 — static source review only)

- **HyperRando's self-defensive limits** (project choices, not engine rules): cap 5000 `objectDealDamage` events per turn after which `ev.suppressed=true`; cap 500 spell casts per turn; allow only two parries per entity (third lands); a no-retaliation flag caps damage dealt to 1. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Docs: `modules/necro.game.system.Damage/` (`#class-Damage.Parameters`, `#enum-Flag`, `#enum-Penetration`, `#enum-Type`, `#func-inflict`, `#func-getBaseDamage`, `#func-knockback`); `events/object/#event-objectTakeDamage`, `#event-objectDeath`; `components/necro.game.data.component.character.HealthComponents/` (health, cursedHealth, invincibility, invincibilityOnHit, spawnInvincibility, damageTypeImmunity, killable); `components/necro.game.data.component.character.AttackComponents/` (`#comp-knockbackable` and related).
- Source: `scripts/necro/game/system/Damage.lua:1-458`; `scripts/necro/game/character/Health.lua` (health handlers); `scripts/necro/game/character/Invincibility.lua:1-81`; `scripts/necro/game/character/Kill.lua:53-110`; `scripts/necro/game/object/Object.lua:119-124`; `scripts/necro/game/object/ObjectEvents.lua:480-606`.
- Wiki: Damage, https://necrodancer.miraheze.org/wiki/Damage.
- Related: [Kill credit](../game-mechanics/kill-credit.md), [Attackability](../game-mechanics/attackability.md), [Movement](../game-mechanics/movement.md).
