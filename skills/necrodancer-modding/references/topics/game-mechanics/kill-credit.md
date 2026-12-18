---
topic: kill-credit
title: Kill credit
group: game-mechanics
coverage: covered
---
# Kill credit

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The per-victim bitmask that decides which rewards a killer receives when an entity dies: `Kill.Credit`, `Kill.disableCredit`, `Kill.checkCredit`, the `killCredit` / `killCreditIgnore` / `killCreditRequireHostileAttacker` components and the `objectDeath` handlers that turn them into `ev.credit`. Damage itself is on [Damage](../game-mechanics/damage.md); teams on [Teams](../game-mechanics/teams.md).

## Verified notes

- **Credit bits (docs-declared).** `Kill.Credit` is an `enum.bitmask`: `CURRENCY 1`, `GROOVE_CHAIN 2`, `SPELL_COOLDOWN 4`, `REGENERATION 8`, `DAMAGE_COUNTDOWN 16`, `INVINCIBILITY 32`, `DASH 64`, `ITEM_DROP 128`, `SOUL 256`, `CAST 512` (`docs: modules/necro.game.character.Kill/#enum-Credit`; declarations `scripts/necro/game/character/Kill.lua:18-29`). `CREDIT_NONE 0` and `CREDIT_ALL -1` are module constants (`Kill.lua:30-31`).
- **Helpers (source-reviewed).** `Kill.disableCredit(entity, mask)` clears bits with `Credit.unmask(entity.killCredit.mask or CREDIT_ALL, mask or CREDIT_ALL)` when the entity has `killCredit` (`Kill.lua:33-37`). `Kill.checkCredit(entity, mask)` returns `entity.killCredit and Credit.check(entity.killCredit.mask, mask)` (`Kill.lua:39-41`). `Kill.getKillerName(entity)` returns a `playerList` name for a controllable entity, otherwise `friendlyName.name` (`Kill.lua:43-51`). The docs module page lists the enum and helpers without prose for each.
- **Component defaults (docs).** `killCredit.mask` defaults to `Kill.CREDIT_ALL`: the entity grants all kill credit to its attacker. `killCreditIgnore.mask` defaults to 0: prevents granting the listed credits regardless of `killCredit.mask`. `killCreditRequireHostileAttacker.removeFlags` defaults to `CREDIT_ALL`: prevents attackers on the same team from getting credit (`docs: components/necro.game.data.component.character.AttackComponents/#comp-killCredit`, `#comp-killCreditIgnore`, `#comp-killCreditRequireHostileAttacker`).
- **Death fires with a credit snapshot.** On `objectDeath`, `checkKillCredit` (filter `killCredit`, order `credit`) sets `ev.credit = entity.killCredit.mask`; `ignoreKillCredit` (filter `killCreditIgnore`, order `creditIgnore`) clears `entity.killCreditIgnore.mask`; `checkHostileAttacker` (filter `killCreditRequireHostileAttacker`, order `checkHostile`) clears `entity.killCreditRequireHostileAttacker.removeFlags` when the killer's team is `NONE` or not hostile to the victim (`Kill.lua:91-110`). These are handlers on the victim's entity. The final `ev.credit` is what reward handlers read.
- **`NO_CREDIT` and death ordering.** The `noCredit` handler on `objectTakeDamage` (filter `killCredit`, order `noCredit`) clears the whole `killCredit.mask` to `CREDIT_NONE` when the lethal, non-suppressed event has `Damage.Flag.NO_CREDIT` (`Kill.lua:53-60`). `checkDeath` (order `death`) then calls `object.die`, passing `killer = ev.killer or ev.attacker`, `killerName`, `damageType = ev.type`, `silent = ev.silentHit`, `attacker`, `weapon` (`Kill.lua:61-76`). `object.die` defaults `damageType` and `credit` to 0 and despawns with the `death` event (`scripts/necro/game/object/Object.lua:119-124`).
- **`kill` is fired on the killer, with the victim in `ev.victim`.** `triggerKillEvent` (`Kill.lua:135-143`) runs if `ev.damageType` does not have `BYPASS_DEATH_TRIGGERS`: it temporarily swaps `ev.entity` to `ev.killer`, keeps the old entity as `ev.victim`, fires `objectEvents.fire('kill', ev.killer, ev)`, and restores the fields. `event.objectKill` is documented with fields `victim`, `credit`, optional `cooldownMultiplier`, `damageType` (`docs: events/object/#event-objectKill`).
- **Who consumes which bit (source-reviewed).** On `event.objectDeath`: `dropInventoryItems` (order `itemDrop`) requires `kill.Credit.checkAll(ev.credit or 0, dropItems.killCredit)` and the death type not matching `bypassFlags` (`Kill.lua:111-124`); `conditionalCurrencyDrop` (order `currencyDrop`) requires `CURRENCY` and a killer not carrying `excludedKillerComponent` (`125-134`). On `event.objectKill`: `currencyBase` (filter `coinMultiplier`) and `minimumCurrencyDropEarly` require `CURRENCY` (`165-172`, `203-213`); `increaseGrooveChain` (filter `grooveChainIncreaseOnKill`) requires `GROOVE_CHAIN` (`238-245`). On `event.holderKill`: `reduceSpellCooldown` requires `SPELL_COOLDOWN`, `incrementRegenerationKillCounter` requires `REGENERATION`, `queueConditionalInvincibilityOnKill` requires `INVINCIBILITY`, and `queueDashOnKill` requires `DASH` (`246-277`). The enum also has `SOUL`, `CAST` and `DAMAGE_COUNTDOWN` consumers elsewhere.
- **Temporary removal and restore.** `grabDenyKillCredit` (filter `grabDenyKillCredit`, order `drops`) stores the victim's credit mask and clears the configured `grabDenyKillCredit` bits while grabbed; `objectUngrab`'s `giveKillCredit` restores the stored mask unless the entity despawned (`Kill.lua:144-164`).
- **Setting a reward subset.** Because `killCredit.mask` is a bitmask, a schema or spawn-time assignment such as `entity.killCredit.mask = Kill.Credit.CURRENCY` limits rewards to currency. `Kill.disableCredit` only clears bits; it cannot add them back. A `destroyedBy` or `noCredit` path may clear them before your change.

## How to do it

1. To inspect eligibility use `Kill.checkCredit(victim, Kill.Credit.GROOVE_CHAIN)` (truthy only when the victim has `killCredit`). There is also `Kill.Credit.checkAll`, used by the inventory drop handler against the item's own mask; do not assume `check` and `checkAll` have the same meaning without reading the enum helper.
2. To deny one reward channel call `Kill.disableCredit(victim, Kill.Credit.CURRENCY)`. To deny all, either use `Kill.disableCredit(victim, Kill.CREDIT_ALL)` or set the mask to `CREDIT_NONE`.
3. To accept rewards only from hostile attackers use `killCreditRequireHostileAttacker = {removeFlags = Kill.CREDIT_ALL}` in the component data; for other conditions register `event.objectDeath` handlers before the `credit` snapshot — the snapshot is computed by the built-in handlers in credit order, so run before them and change the victim's mask (not `ev.credit`) if you want the result included.
4. To reward a custom kill, register on `event.objectKill` (filter your killer type) and read `ev.credit` and `ev.victim`; the event is fired on the killer with the victim already swapped into `ev.victim`.

## Minimal example

```lua
local Kill = require "necro.game.character.Kill"

-- Source-inferred shape, not run in-game.
if Kill.checkCredit(victim, Kill.Credit.GROOVE_CHAIN) then
    -- the kill would feed the groove chain
end
Kill.disableCredit(victim, Kill.Credit.CURRENCY) -- no currency reward

event.objectKill.add("myModKillReward", { filter = "myModKiller" }, function(ev)
    -- ev.victim is the dead entity, ev.credit the final bitmask
end)
```

## Pitfalls and review checks

- `killCredit.mask` is consumable state. `grabDenyKillCredit`, `NO_CREDIT`, and other code can clear or replace bits before the death; check at the point of death rather than caching 'this monster always gives X'.
- `Kill.disableCredit` cannot add bits, and `Kill.checkCredit` returns `nil` (not false) for a victim with no `killCredit` component; both are falsy in Lua but treat nil specially if you serialise the value.
- `objectKill` runs on the killer. Reading `ev.entity` there gives the killer, not the victim; the victim is `ev.victim` during that event. Do not read the victim's `killable.dead` through `ev.entity`.
- `ev.credit` is a snapshot taken at `credit`. Clearing `victim.killCredit.mask` after that point will not change this death's rewards.
- `BYPASS_DEATH_TRIGGERS` skips the `kill` event entirely. Do not rely on `objectKill` for cleanup after such damage.
- Same-team attackers do not get credit by default through `killCreditRequireHostileAttacker`, but they may still deal damage; credit eligibility and `Attack.isAttackable` are separate checks.
- `object.die` defaults `credit` to 0 when called outside the damage path, so a manual death is credited only if you pass a credit mask.

## Open questions

- Consumers in other files for `SOUL`, `CAST` and `DAMAGE_COUNTDOWN` were only located by enum usage, not read line-by-line.
- The wiki has no article on kill credit (a wiki search returned no page), so there is no gameplay-level check to reconcile with the source.
- No game run was performed; all statements are docs-declared or source-reviewed.

## Sources read

- Docs: `modules/necro.game.character.Kill/` (`#enum-Credit`, `#func-disableCredit`, `#func-checkCredit`, `#func-getKillerName`); `components/necro.game.data.component.character.AttackComponents/#comp-killCredit`, `#comp-killCreditIgnore`, `#comp-killCreditRequireHostileAttacker`, `#comp-dropTombstoneOnDeath`; `events/object/#event-objectDeath`, `#event-objectKill`.
- Source: `scripts/necro/game/character/Kill.lua:1-295` (main sections); `scripts/necro/game/object/Object.lua:119-134`; `scripts/necro/game/object/ObjectEvents.lua` (objectDeath order).
- Wiki: no article used.
- Related: [Damage](../game-mechanics/damage.md), [Teams](../game-mechanics/teams.md), [Attackability](../game-mechanics/attackability.md).
