# Community guide digest — Danizk0, DoubleStar and yuka

**Source:** Danizk0, [Introduction to Crypt of The Necrodancer modding](https://mod.io/g/crypt/r/introduction-to-crypt-of-the-necrodancer-synchrony-modding), a mod.io community guide. At capture the page showed 88 min read and Updated 3y 8mo ago (captured 2026-12-18). User confirmed it is official-liked; **it is not the official API manual**. Provenance, capture time and extract SHA-256 are in the communityGuides block of [data/snapshot.json](../data/snapshot.json).

**Also digested here:** yuka, [NecroDancer Mod Guide](https://docs.google.com/document/d/1xTo-_QDvhZRL0ov7uTy_-ay8QLK2yT3b0wIaf5EU6AM/edit?pli=1&tab=t.0) (2023-04-29), a community Google Doc linked from the official Synchrony docs landing page. Cached extract: `gdoc-guide-export.txt`, 27,554 B, SHA-256 `a4448e8311a51a0ccd4288d360cc5e194406291a277cb199258288f425d85dfb`; HTML capture SHA-256 `4a5b0e83a04a0342328238687e587c40cb17d55021d5aa738d8374111ece1dfb`. See §9; snapshots and hashes are in data/snapshot.json.
**How to use this:** This is an English digest and verification log, not a substitute for docs/Lua. For the first item follow [new-item.md](new-item.md); this page helps build the mental model of why things are written that way. Verify API names, fields, order and defaults with docs.py / source.py. The original is long (88 min); follow the section links below when you want the full treatment.

**Verification state (v4.2.1-b5713, 2026-12-18):** this pass checked the high-risk statements against docs and Lua, and records the result in each section. I did not recreate and run HatMod end-to-end or test anything in game. Statements not checked are labelled "guide claim". The guide's images and code screenshots are absent from the extracted text, so this page does not invent a complete code listing.

## 1. Four things to tell apart

- **Entity type (blueprint) vs entity (instance)**: in entitySchema* events, `ev.entity` is the **type**, so changing it affects every future instance of that type. Ordinary gameplay events get the real instance. You cannot add or remove components dynamically on a type or an instance; you can change instance field values (except constant fields).
- **Component**: a data table attached to a type or instance. Available components and fields come from the components/ manual section and v4.2.1 Lua; look them up first. A component with no fields is `{}`.
- **Schema event**: e.g. `entitySchemaLoadNamedEntity`, `entitySchemaLoadItem`. These run while blueprints are generated, not as run-time callbacks.
- **Handler**: the callback given to `event.<Event>.add/override`. Handler names, callback keys and component names receive the mod namespace prefix (field names do not).

## 2. Change components on the type, not on one instance

In schema events:

- Attach an existing component: `ev.entity.someComponent = {}` (defaults apply).
- Change one field of a component that is already attached: `ev.entity.consumableHeal.maxHealth = 2` — this preserves the other fields.
- Assigning a whole table, `ev.entity.consumableHeal = { maxHealth = 2 }`, overwrites the other fields of the old table (the guide uses apples with `health=2`). Read the current value first, or use dot access to mutate only the field you need.
- Removal: `ev.entity.someComponent = nil`. When removing a component inherited from a template inside the `components` list of `customEntities.extend`, the guide says to use `someComponent = false` (Lua table-literal `nil` is the same as omitting the key). This is a guide claim; run a small experiment before relying on it in a complex template.
- The `data = { hint = "...", slot = "head" }` argument to `customEntities.extend` is the older shortcut. New code can use `itemHintLabel` / `itemSlot` directly; see [new-item.md](new-item.md). `customEntities.register` creates a brand-new type with no template; `extend` is for item/enemy/player templates.
- The guide warns that `print(ev.entity)` is affected by the proxy and shows only components that have been accessed; `print(ev.entity.someComponent)` is more reliable. Check that a component exists before using it.

For more detail on component fields see [Components](topics/technical-concepts/components.md). **Outside the customEntities.extend component-table shorthand, the guide says each component value passed to components.register is an array of field descriptors**; the source confirms this, as shown next.

## 3. Handler order, sequence, filter and override

Full ordering rules are in [Events](topics/technical-concepts/events.md); this section records the guide parts that are easiest to get wrong.

**Within one order bucket**, the source ordering is (`EntitySelector.lua:10-21`, `Events.lua:11-84`):

1. Lower `sequence` first (default 0; built-ins are also 0; negative values and floats are allowed).
2. Equal sequence: mod handlers come before built-in handlers.
3. Same mod and sequence: descending `modPriority` (mod load order), then handler name lexicographically.

So the guide's "sequence < 0 always comes before every built-in" is true only **within the same order bucket**. The order bucket itself has higher priority; sequence cannot jump buckets. To run after a built-in in the same bucket use `sequence = 1` (for example, so that a handler runs after damage is applied). Do not invent order keys that the event page does not list.

**filter** checks component presence only, not field values. `filter = "enemyPoolZone4"` is valid, and `filter = {"enemyPoolZone4","grab"}` requires **all** listed components, not OR. The source also supports a leading `!` on a string as negation (`filter="!chargeRedirectOnHit"`). This prefix is an implementation detail of `EntitySelector.entityHasComponents` (`EntitySelector.lua:41-55`). Do not use a filter for runtime conditions; keep null-safe field checks in the callback.

**Enum selectors** use `{key = ...}` instead of filter/order. For example the key for `entitySchemaLoadNamedItem` is the name in necrodancer.xml, and `dragon` will match several kinds of dragon. The **non-Named versions**, `entitySchemaLoadItem` / `entitySchemaLoadEnemy`, fire for every type and do not accept filter/key; check `if ev.entity.someComponent then ...` inside the callback. The guide emphasises this check.

**override**: `event.spellcast.override("original handler name", {sequence=...}, function(func, ev) ... end)` replaces one named existing handler, not the whole event. `func(ev)` is the original function. Call it on every path you do not intend to replace; multiple overrides genuinely stack. Check docs `overview/#event-overrides` and `Events.lua` for the exact signature and order, and use docs.py to look up the current handler name.

## 4. Custom components: register an array of field descriptors

The guide's `components.register` code screenshot was not extractable as text. The minimum shape below is rewritten from the v4.2.1 source (not a game-observed example):

```lua
local components = require "necro.game.data.Components"

components.register({
    inedibleFood = {                         -- becomes <Namespace>_inedibleFood
        components.field.bool("active", false),
        components.field.int("biteAttempts", 0),
    },
})
```

- The value in `components.register(table)` is an **array of field descriptors**, traversed with `ipairs` (`Components.lua:242-279`). It must **not** be a keyed table such as `inedibleFood = { active = components.field.bool(...) }`. A component with no fields can be `{}`.
- The call above is top-level registration. Field helpers are `components.field.bool/int/enum/float/entityID/string/table` plus the constant variants. `components.field.bool(name, default)`; the enum variant takes an enum argument. Field names do not get a mod prefix; a bare component name is automatically prefixed with `<Namespace>_`, and an already matching prefix is not added twice (`ScriptMetaInfo.lua:53-67,69-89`).
- Components, enums and event registrations belong at load time. At runtime, attach existing components through schema events or set values on instances; do not call `components.register` inside an ordinary gameplay callback.
- Other registration helpers: `components.dependency(target)` / `components.registerDependency`; see [Components](topics/technical-concepts/components.md).

## 5. Item pools and unlocks (around guide lines 378-537)

Weight → tier → itemPool* overrides and the `data.chestChance` derivation are covered in section 3 of [new-item.md](new-item.md) and in [item-lifecycle.md](item-lifecycle.md), and are not repeated here. The guide adds these reusable adjacents (**guide claims not yet checked item-by-item against v4.2.1 source or tested**):

- Each weight list is indexed by item tier; the last value repeats at higher tiers. 0 means it never appears and weights are relative, not probabilities. This agrees with v4.2.1 `ItemGeneration.lua:216,276-291`.
- Common unlock-related components: `itemCleanable` (Janitor room), `itemDiamondDealable` (Diamond Dealer), `itemUnlockable` (must be unlocked before single-zone play). `itemUnlockable.key` is the item name; for material weapons use the base weapon name. The guide says there is no official API to make a shop NPC sell it.
- For a new weapon, add `itemUnlockOnPickup` to **every material**. For the Weaponmaster room you also have to spawn it yourself and set `itemTraining.active = true`. Unlock progress lives in the progression table in `SynchronyConfig.lua`; do not hand-edit your save (being locked is normal).
- `collision.Type` / `itemBan.Flag` and similar values are bitmasks: use `mask()/unmask()/check()/checkAll()/inspect()`, not `+`. The source `Enum.lua:309-332` does define these helpers (see [Enumerations](topics/technical-concepts/enumerations.md)).
- Optional interop: `gameMod.isModLoaded("full mod.io name, including suffix")`. Put hard dependencies in `mod.json` dependencies (current version rules: docs/menu). Do not `require` a module from a mod that is not enabled.
- Dynamic items such as `DynChar_dynamicItem` also need the `gameMod.isModLoaded` precondition, checked in EntitySchema as the guide describes.

## 6. Adding behaviour to an item: spellcast, swipe and holder events

- A spellcast is a briefly created entity, **not an Object**; it cannot be created with `object.spawn`. It is normally created by `spell.cast(...)`; the guide reads facing as `ev.holder.facingDirection.direction` to cast. Docs locations: `modules/necro.game.spell.Spell/`, `events/spell/#event-spellcast`.
- To react when the holder of an item with a given component takes damage, use a **holder** event (e.g. `event.holderTakeDamage`): `ev.entity` is the item, `ev.holder` is its holder. `filter` tests components on the **item**; no filter matches any holder. The guide notes that only objects with `itemUser` are holders (shop racks or containers may not be).
- `spellcastCoreSwipe` points to a swipe type. New swipes are registered with `event.swipe` (docs location events/visuals/). The guide lists these callback arguments: `type, x, y, dx, dy, direction, attacker, data, parent, mirrorX, mirrorY, frameY, autoScaleX`. `type/x/y/attacker/direction` are for creating a swipe, not for registering the swipe; print the `event.swipe` callback arguments to confirm. Swipe names are **not** namespace-prefixed automatically, so give yours a prefix.
- Before registering or calling any of these, still run `docs.py search "spellcastCoreSwipe"` and read `event.spellcast` for the current fields and signatures. This guide explains concepts, not the field table.

## 7. RNG: do not use math.random, and do not steal a channel

- `math.random` gives different results across clients under multiplayer/rollback. Use `require "necro.game.system.RNG"` (module path `scripts/necro/game/system/RNG.lua`) and `rng.*`. `rng.range` is inclusive at both ends, `rng.roll` takes a 0..1 probability, and `rng.shuffle`, `rng.choice` etc. are documented in the manual.
- **Use one channel per independent random source.** Do not hard-code a numeric channel: `local CH = rng.Channel.extend("MY_CHANNEL")` (once at top level). The 2026-12-18 source confirms `EnumObject.extend` runs `scriptMetaInfo.prefixWithNamespace` and adds `<Namespace>_` automatically (`Enum.lua:171-183`, `ScriptMetaInfo.lua:53-67`). Therefore the guide's advice to add the namespace yourself is not required, though it is harmless; passing `MyMod_MY_CHANNEL` does not add the prefix twice.
- A numeric channel keeps its state in `snapshot.levelVariable` and initialises from `currentLevel.getSeed/getNumber/channel` (`RNG.lua:42,56-75`): **it starts over on level change**, so the same seed can give different decisions per floor. For level-independent randomness use an entity's table channel; `rng.makeChannel(seed1,seed2,seed3)` returns `{random={state1,state2,state3}}` and advances 10 steps (`RNG.lua:115-129`), so you can store that table in a component field.
- The 2022 guide says a channel put on an entity's `random` component is unseeded and same seed does not guarantee identical outcomes. This pass did not re-test that. For reproducible RNG, call `rng.makeChannel` with a seed from a numeric channel and store the result in an entity field; then A/B it on the current version.
- Sharing one channel across sources lets one source influence the other's results. Give fighting/drops/shop separate channels. Do not let `pairs` order choose random outcomes; sort first.

## 8. Guide statements that are outdated or easy to misread (checked this pass)

| Guide wording | What v4.2.1 says in this pass |
|---|---|
| "sequence <0 puts a handler before every built-in" | True only **within the same order bucket**; order is the primary sort key. |
| "object.spawn returns an entity ID" | Docs signature `Object.spawn(objectType, x, y, attributes): Entity`. The return is the Entity wrapper; save its `.id` if you want an ID. |
| `entityGenerator.variant()` spelling | Did not treat the screenshot as a contract. The docs module name is `EntityGenerator` (require `necro.game.data.EntityGenerator`); `variant(ev,suffix)` exists but its page has no body, so check source.py for the implementation. |
| "A channel is safe only if you add the namespace manually" | Source `rng.Channel.extend` calls `prefixWithNamespace` and adds the prefix automatically (existing prefixes are recognised); manual prefixing is also fine. |
| "entitySchemaLoadItem also supports filter/key" | Non-Named schema events do not accept filter/key; check `ev.entity.<component>` in the callback. Only the Named enum-selector events use a key. |
| Old publishing flow, `Shift+8/9` editors, current mod.io tag behaviour | 2022 guide content, **not re-checked for v4.2.1**; do not copy it as a rule. |

## 9. yuka's NecroDancer Mod Guide (2023-04-29; statically spot-checked 2026-12-19)

**What it is.** A beginner walkthrough built around three tiny mods — HeartEveryLevel, SkeletonBuff and GlowySkeleton — then debugging with prints. It says Synchrony DLC is required (written before Synchrony was bundled). We checked that the API names below exist in the v4.2.1 docs/Lua; we did not re-create or run the examples. The extracted text lost code screenshots, so the snippets below come from yuka's explicit "Putting it together" blocks in the extract (L232-256, 425-492).

- **Event + relative spawn (HeartEveryLevel).** At load time register `event.levelLoad.add("spawn", {order="entities"}, function(ev) object.spawn("MiscHeartContainer", 1, 0) end)`, requiring `necro.event.Event` and `necro.game.object.Object`. The guide uses (1,0) relative to the player start for a Heart Container; the docs confirm `Object.spawn(objectType, x, y, attributes): Entity` (it returns the Entity wrapper, not an ID). The guide's next example, `FoodCookies`, uses the same handler. This is a level-start spawn, not a per-beat callback.
- **Marker component → schema hook → filter (SkeletonBuff).** A zero-field marker is registered with `components.register{ damageBuff = {} }`; the code refers to it as `SkeletonBuff_damageBuff` (namespace prefixing applies to components). Use `event.entitySchemaLoadNamedEnemy.add("addSkeletonBuffComponent", {key="skeleton", sequence=1}, function(ev) ev.entity.SkeletonBuff_damageBuff = {} end)`, then filter the damage handler: `event.objectDealDamage.add("increaseSkeletonDamage", {order="baseIncrease", filter="SkeletonBuff_damageBuff"}, function(ev) ev.damage = ev.damage + 1 end)`. Note the guide's marker is an **empty field list**; for fields the syntax is an array of descriptors — its GlowySkeleton code uses `glowy = { field.int32("turn", 0) }` (verified in Components.field docs).
- **Template variant + custom animation (GlowySkeleton).** `customEntities.extend{ name="GlowySkeleton", template=customEntities.template.enemy("skeleton",1), components={ friendlyName={name="Glowy Skeleton"}, innateAttack={damage=2}, GlowySkeleton_glowy={turn=0}, sprite={texture="mods/GlowySkeleton/sprites/glowyskeleton.png", width=24, height=28}, customAnimation={frames={17,18,19,20}} } }`. Use the **singular `customAnimation`** exactly as the code/docs do — the guide's prose also types "customAnimations", which the docs search does not confirm for the component name. Turn it on/off with `entity.customAnimation.active = true/false`. The guide notes `innateAttack.damage` is a const field: change damage via an event handler, not by assigning over it.
- **Turn processing (GlowySkeleton).** `for entity in ecs.entitiesWithComponents{"GlowySkeleton_glowy"} do` comes from `require "system.game.Entities"` (docs: Entities.entitiesWithComponents(componentNames): table). The example uses `event.turn.add("updateGlowyStatus", {order="nextTurnEffect"}, ...)`, guards with `if entity.gameObject.active then ... end`, counts `GlowySkeleton_glowy.turn` down to 0, sets `customAnimation.active`, and sets `entity.beatDelay.counter = 0` at the glow start so the attack lines up. The guide warns that a turn event is not exactly "one per beat" for every character: Bard, extra missed-beat turns and co-op actors can produce turns where `ev.isPlayerTurn` is nil (guide claim, not re-tested here). The order slot's placement is explained on the docs event.turn page.
- **Debugging.** `print(ev)` / `print(ev.entity.name)` writes to the console and to NecroDancer.log; a handler that does not print is not running. The guide's "Ctrl+Shift+F1 opens the debug console" is **outdated for v4.2.1**: enable the debug console and press **Shift+F4** (hold Shift then F4) — see [live-reload.md](live-reload.md). Its warning that active mods disable leaderboards/achievements and its Level Editor UI steps are historical and were not rechecked here. The code screenshots are missing from the extract, so use docs/Lua rather than guessing their contents.

**yuka's desync field list (quoted and source-checked separately):** the guide's practical warnings about `pairs`, `math.random`, `playerList` and client-local events were folded into the source-cited checklist in [Synchronization § Desync checklist](topics/technical-concepts/synchronization.md#desync-checklist--yukas-field-notes-2023-04-29). That list reinforces the default rule: unless the user explicitly waives determinism, gameplay changes must preserve multiplayer and replay determinism.

Docs spot-check: events/level/#event-levelLoad; modules/necro.game.object.Object/; events/entitySchema/#event-entitySchemaLoadNamedEnemy; events/object/#event-objectDealDamage; components/necro.game.data.component.graphics.AnimationComponents/#comp-customAnimation; modules/system.game.Entities/#func-entitiesWithComponents; components/…/HealthItemComponents (field.int32). No gameplay test was run.

**Boundary:** this pass did only static docs and Lua checks; HatMod was not run, and spellcast, unlocks, RNG and a component.register sample were not tested in game. The actual game remains the final oracle via logs/screenshots.

Related: [Scripting contract](scripting-contract.md) · [Events](topics/technical-concepts/events.md) · [Filters](topics/technical-concepts/filters.md) · [Components](topics/technical-concepts/components.md) · [Enumerations](topics/technical-concepts/enumerations.md) · [Synchronization](topics/technical-concepts/synchronization.md) · [Entities](topics/technical-concepts/entities.md) · [Topic index](topic-index.md)
