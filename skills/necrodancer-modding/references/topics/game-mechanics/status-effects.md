---
topic: status-effects
title: Status effects
group: game-mechanics
coverage: covered
---
# Status effects

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The shared turn-based status bookkeeping in `necro.game.system.StatusEffect`: the `remainingTurns` / `permanent` fields, registration, turn ticks, level-change resets, and the two worked examples `Freeze` and `Confusion`. It also separates this registry from other components that merely own a `remainingTurns` field. Related: [Activation](../game-mechanics/activation.md), [Movement](../game-mechanics/movement.md), [Attackability](../game-mechanics/attackability.md).

## Verified notes

- **The contract (docs).** `StatusEffect.Component` has `boolean permanent` and `number remainingTurns`. The module declares `register(component, endCallback, turnOrder): function`, `isActive(status): boolean` and `isVisuallyActive(status, blinkPeriod)` (docs: `modules/necro.game.system.StatusEffect/`). “status” here is the component instance (for example `entity.freezable`), not an entity.
- **register builds the clock (source).** `register` installs a `turn` handler named `<component>TickDown` at `turnOrder` (default `statusEffects`) and a `gameStateLevel` reset handler; it returns a predicate `function(entity) → entity[component].remainingTurns > 0 or entity[component].permanent` (`scripts/necro/game/system/StatusEffect.lua:18-45`). On each turn, for active entities that have the component and `remainingTurns > 0`, the field is decremented; when it reaches 0 and the status is not permanent, the end callback runs (`18-30`). On a level reset, entities with remaining time and no `permanent` flag get the callback and then `remainingTurns = 0` (`31-41`). A string `endCallback` is wrapped into `objectEvents.fire<EndEvent>(entity)` (`10-16`); a function is called directly with the entity.
- **Predicates (source).** `isActive` is `permanent or remainingTurns > 0`. `isVisuallyActive` is true for `permanent`, for `remainingTurns > 1`, and for the final turn during the first half of each `blinkPeriod` (`52-54`). `isActive` is the gameplay question; `isVisuallyActive` is only a HUD/blink styling helper.
- **Built-in registrations (source).** `Confusion.lua:10` registers `confusable` with `unconfuse`; `Freeze.lua:29` registers `freezable` with `unfreeze` and turn order `freezeTickDown`; `Invincibility.lua:9` registers `invincibility` with no callback and a dedicated order; `RhythmLeniency.lua:7` registers `rhythmLeniency`; `SizeModifier.lua:29-30` registers `gigantism` / `dwarfism`; `Shield.lua:20` registers `barrier`. Mods use the same API: `mods/Sync/item/SpellCharm.lua:282` registers `Sync_charmable` and `mods/CryptArena/CryptArena/game/season/spell/SeasonSpellProjection.lua:242` registers `CryptArena_projector` with the `invincibility` turn order.
- **Freeze (docs + source).** `Freeze.Type` is `ICE`=1, `STONE`=2, `INVISIBLE`=3; the module exports `isFrozen(entity)`, `inflict(entity, turns, type)` and `thaw(entity)` (docs: `modules/necro.game.character.Freeze/`). `inflict` only fires the `freeze` object event when the entity has `freezable`; the default type is `ICE` (`scripts/necro/game/character/Freeze.lua:31-42`). `thaw` fires `unfreeze` (`44-46`). The event handlers implement stacking (+1 turn when the entity was already frozen with no pending action), `addFreezeTime` (`remainingTurns += turns`; `permanent = permanent or turns == nil`), reset (`68-75`), blocking `character.canAct` (`76-84`), attackability and directional movement, and thawing on positive damage for `freezableThawOnHit` (`120-130`). `freezable` also stores `pendingAction` and a `type` (`FreezeComponents`). The docs expose `event.objectFreeze` with `turns` and `Freeze.Type type` (docs: `events/object/#event-objectFreeze`).
- **Confusion (source).** `Confusion.lua` registers `confusable` with `unconfuse` (`10`), exposes `inflict` / `clear` (`16-24`), mirrors the argument of `apply(entity, direction)` (`26-28`), negates the `objectDirection` vector and mirrors its direction (`30-40`), and deals with dig strength and the pre-AI override (`48-59, `75-82`). Its data fields are just `remainingTurns` and `permanent`. Mirroring happens in the `objectDirection` handler; a mod that moves an entity by writing coordinates directly bypasses it.
- **Do not conflate the shared clock with every timer.** A docs field search finds `remainingTurns` on things such as `invincibility`, `barrier`, `gigantism`/`dwarfism`, `rhythmLeniency` and `innateAttackInhibitTemporarily`. Some are registered through `StatusEffect` (above); others implement their own handlers. Before treating a component as a standard status, look for its `statusEffect.register` call or its own tick handler rather than assuming the field's semantics.
- **Wiki coverage.** The wiki has no consolidated Status effects page; the mechanics here rest on the docs module and Lua source rather than a wiki article.

## How to do it

1. Declare a component with the `StatusEffect.Component` shape (`remainingTurns = 0`, `permanent = false`) on your entity, and give the relevant game code a reason to treat that component as a status (a `movement`/`objectDirection` handler, a damage modifier, a HUD read). The registry only counts down; it cannot make a status do anything by itself (`StatusEffect.lua:18-45`).
2. Call `local isStunned = StatusEffect.register("myModStun", endCallback, "statusEffects")` once during your mod's script load. Use the returned predicate at your effect sites. The component name must be your real component name, not a label.
3. Start, refresh or end the status by writing `entity.myModStun.remainingTurns = turns` (and `permanent = false`). To make it permanent, set `permanent = true` and leave `remainingTurns` non-zero so `isActive` stays true. Nothing in `register` inflicts the status for you.
4. Use `isVisuallyActive(status, blinkPeriod)` in HUD/render code if you want the last turn to blink; use `isActive` for gameplay checks. Provide a string event name as `endCallback` when the engine should fire an `object…` event, or a function for local cleanup; both receive the entity (`StatusEffect.lua:10-16`).

## Minimal example

```lua
local StatusEffect = require "necro.game.system.StatusEffect"

-- Source-inferred (not run in-game). The entity schema must declare
-- "myModStun" with remainingTurns = 0 and permanent = false.
local isStunned = StatusEffect.register("myModStun", function(entity)
    -- Optional cleanup when the clock reaches 0 or the level resets.
end, "statusEffects")

local function stun(entity, turns)
    entity.myModStun.remainingTurns = turns
    entity.myModStun.permanent = false
end

if isStunned(entity) then
    -- Your own movement or action rule, not supplied by StatusEffect.
end
```

## Pitfalls and review checks

- `register` does not inflict anything. A component with `remainingTurns = 1` is only a number until your code sets it and reads `isActive` (`StatusEffect.lua:43-50`).
- The tick runs only while `gameObject.active` is true, so an off-level or inactive entity's timer does not advance (`18-30`). Decide whether that is acceptable for your effect.
- On a level change, a non-permanent status with time remaining gets its end callback and `remainingTurns = 0`. A permanent status is left alone by the reset; do not expect it to be cleared for free (`31-41`).
- The end callback fires after the counter has become 0 on a tick, so a callback that reads the field sees 0. For `permanent = true` the callback is not fired on tick or reset.
- `isVisuallyActive` changes with animation time and is not a correctness predicate (`52-54`). Do not gate damage or turns on it.
- All statuses registered with the default turn order share `statusEffects` and execute in registration order there; if your status must be cleared before a builder's action check, pass a dedicated turn order as Freeze does (`Freeze.lua:29`) rather than relying on same-order registration order.
- Freeze has custom stacking (+1) and a `pendingAction` flag; Confusion rewrites directional input. Copying `remainingTurns = turns` from either without their registration call loses the stacking, blocking and visual handlers (`Freeze.lua:54-130`; `Confusion.lua:30-40`).
- Rooting an entity by setting `canAct = false` without restoring it (or by relying on a timer) can leave it frozen after the status ends. Put restoration in the `endCallback` path.

## Open questions

- No game run was performed; statements are docs-declared or source-reviewed.
- The docs module has little prose beyond the three declarations; which components are officially “status effects” (beyond the source registrations read) is not enumerated there.
- `innateAttackInhibitTemporarily`, `barrier`, `invincibility` and `rhythmLeniency` were found in a docs field search but their full tick handlers were not read. Do not generalise the Freeze/Confusion rules to them.
- The turn-order before/after relationship of `statusEffects` versus other turn handlers (`event.turn` ordering) was not traced end-to-end.
- Wiki has no consolidated page; the wiki's individual spell/item pages were not used for these API claims.

## Sources read

- Docs: `modules/necro.game.system.StatusEffect/`; `modules/necro.game.character.Freeze/`; `events/object/#event-objectFreeze`; `FreezeComponents` (`freezable`, `freezableThawOnHit`, `freezablePreventActions`, `freezableInhibitKnockback`, `freezeAttackableFlags`); `ConfusionComponents` (`confusable`).
- Lua: `scripts/necro/game/system/StatusEffect.lua:1-56`; `scripts/necro/game/character/Freeze.lua:1-161`; `scripts/necro/game/character/Confusion.lua:1-84`; registrations in `Invincibility.lua:9`, `RhythmLeniency.lua:7`, `SizeModifier.lua:29-30`, `Shield.lua:20`; `mods/Sync/item/SpellCharm.lua:282`; `mods/CryptArena/CryptArena/game/season/spell/SeasonSpellProjection.lua:242`.
- Related: [Activation](../game-mechanics/activation.md), [Movement](../game-mechanics/movement.md), [Attackability](../game-mechanics/attackability.md), [Topic index](../../topic-index.md).
