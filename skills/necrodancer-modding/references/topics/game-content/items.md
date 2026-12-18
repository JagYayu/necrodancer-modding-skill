---
topic: items
title: Items
group: game-content
coverage: covered
---
# Items

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Item prototypes: registering one with `customEntities.template.item()` / `customEntities.extend`, the `event.entitySchemaLoadItem` selector chain, the component families for slot, price, effects and loot pools, and the points where a handler can attach. The step-by-step build is [New item recipe](../../new-item.md); full pickup/equip/create/destroy behavior is [Item lifecycle](../../item-lifecycle.md); pool mechanics are [Item pools](../game-mechanics/item-pools.md) and bans are [Item bans](../game-mechanics/item-bans.md). Spell items are wired through [Spells](spells.md).

## Verified notes

- **Item load chain order.** `itemLoadSelector` in `scripts/necro/game/data/EntityGenerator.lua:27-43` runs `common, itemPools, graphics, weapon, weaponPattern, weaponMaterial, currency, action, overrides, slotOverrides, namedOverrides, weaponPostProcess, itemBans, uncertainty, mystery`. `generateItem(data)` (`:192-200`) does `makeParams`, sets `params.flags = extractBooleanFlags(data)`, fires the selector and returns `params.entities`. The flags object is how `itemPools` / `spellActionItems` handlers test `ev.flags.isScroll` and `ev.flags.useGreater` (`CommonSpellItem.lua:79-99`). The documentation lists the same ordered handler table at `docs: events/entitySchema/#event-entitySchemaLoadItem`.
- **Three item-facing schema hooks.** `event.entitySchemaLoadItem` is the general per-item selector; `event.entitySchemaLoadSlotItem` is keyed by slot name (the spell handler registers `add("spell", "spell", fn)` at `scripts/necro/game/data/item/CommonSpellItem.lua:51-78`); `event.entitySchemaLoadNamedItem` is keyed by an XML item name and is the tweak seam for vanilla definitions (`docs: events/entitySchema/#event-entitySchemaLoadNamedItem`, `#event-entitySchemaLoadSlotItem`).
- **Creating an item from a template.** `customEntities.template.item(xmlName)` is `{typeName = "item", generator = entityGenerator.generateItem, xmlGetter = gameXML.getItemData, xmlArg1 = xmlName}` (`scripts/necro/game/data/CustomEntities.lua:30-37`). `customEntities.extend(parameters)` (`:48-110`) builds `xmlData` from the XML getter (or `{}` when there is no template argument), clears the item template's old `chestChance`, `shopChance`, `lockedChestChance`, `lockedShopChance` and `urnChance` (`:75-82`), merges your `data` (`:84-86`), sets `xmlData.name` / `xmlData.customName`, calls `generateItem`, then merges `components[i]` after the generator (`:102-104`). Unlock/mapping fields are cleared unless `preserveMappingComponents` is true (`:94-100`); `modifier(definition, i)` may replace a definition (`:106`). The manual parameters are `name`, `template`, `components`, `data`, `preserveMappingComponents`, `modifier` (`docs: modules/necro.game.data.CustomEntities/`).
- **Field components, not free-form keys.** The slot is a component and its `name` is an enum value, not a label: `itemSlot = { name = "ring" }` from the `ItemSlot.Type` enum (`docs: modules/necro.game.item.ItemSlot/#enum-Type`; list in `scripts/necro/game/item/ItemSlot.lua:8-38`). `itemPrice` has `coins`, `blood` and `diamonds`; `itemAttackDamageIncrease` is `increase`; `itemHealOnFirstPickup` and `itemHealOnLevelChange` take `health` (`docs: components/necro.game.data.component.item.HealthItemComponents/`; source `scripts/necro/game/data/component/item/HealthItemComponents.lua:9-35`, implementation `scripts/necro/game/item/HealthItem.lua:132-163`). The recipe in [../../new-item.md](../../new-item.md) joins these into a console-spawnable ring.
- **Pool membership lives in level-generation components.** `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:69-122` defines `itemPoolChest`, `itemPoolLockedChest`, `itemPoolShop`, `itemPoolLockedShop`, `itemPoolUrn`, `itemPoolSecret`, `itemPoolPurpleChest`, `itemPoolBlackChest`, `itemPoolRedChest` and the rest of the `ItemGeneration.Pool` enum (`docs: modules/necro.game.item.ItemGeneration/#enum-Pool`). Each takes `{ weights = { ... } }`. At generation the tier is `currentLevel.getFloor() + (currentLevel.getDepth() > 1 and 1 or 0) + (ev.levelBonus or 0)` and the weight is `weights[tier] or weights[#weights] or 0` (`scripts/necro/game/item/ItemGeneration.lua:216, 276-291`). Weights are relative, not percentages.
- **Two pool routes with different timing.** `data.chestChance` / `shopChance`-style strings are processed by the `itemPools` handler (`ItemGeneration.lua:75-98`) and chest chances also derive `itemPoolSecret` and a slot-dependent purple/black/red chest pool (`:100-126`). Direct `itemPool*` components are merged after `itemPools` has run, so they do not derive other pools: declaring `itemPoolChest` alone adds only that pool (see [../../new-item.md](../../new-item.md) `3, which documents this from the same source ranges).
- **Pickup and inventory in one line each.** Pickup is handled in `scripts/necro/game/item/ItemPickup.lua:104-118` with a `suppressPickup` short-circuit at `:94-102`; the inventory record uses `items` / `itemSlots` (`scripts/necro/game/item/Inventory.lua`), `item.dropped` / `item.holder` fields, and `items.equip`/`unequip` at `:374-398`. `item.equipped` is assigned at `Inventory.lua:748-756` and holder events are routed to equipped items through `scripts/necro/game/object/ObjectSelector.lua:60-76`. All detail and the create/destroy/transmute call map are in [Item lifecycle](../../item-lifecycle.md).
- **Spell-slot items.** The `entitySchemaLoadSlotItem` "spell" handler derives `itemCastOnUse.spell` from the item name (`name:match("spell_([^_]*)")` → `Spellcast` + capitalized name, or a `spellTypes` override), adds `spellCooldownKills`, `spellBloodMagic`, `spellReusable`, `itemHUDCooldown` etc. (`CommonSpellItem.lua:1-78`). Scrolls get their cast from `entitySchemaLoadItem`'s `spellActionItems` handler (`:79-99`). Those components are for the item, not for the spellcast (`docs: components/necro.game.data.component.item.SpellItemComponents/`).
- **What the template costs you.** Passing an existing item name as the `template.item(xmlName)` argument inherits its XML fields, but `extend` wipes the five chance fields before your `data` is merged (`CustomEntities.lua:75-86`), so old drop probabilities must be restated or replaced by explicit components.

## How to do it

1. Pick a bare `name` (the prefix is added by `validateAndPrefix`, giving `<namespace>_<name>`) and a `template`: `customEntities.template.item()` for a new item or `customEntities.template.item("SomeItemXmlName")` to inherit.
2. In `components` give `friendlyName.name`, `itemSlot.name` (enum, e.g. `"ring"`), a `sprite` with the RGBA texture (`24x24` is the native item size), `itemPrice = { coins = ..., blood = ... }`, the effect components, and every `itemPool*` you want. Put spell-item extras (`itemCastOnUse`, `spellReusable`, `spellCooldownKills`) only on an item whose `itemSlot.name` is `"spell"`.
3. Choose one pool route: explicit `itemPool*` components, or `data = { chestChance = "...", shopChance = "..." }` if you want the derived pools. Do not assume a direct `itemPoolChest` component derives `itemPoolSecret`.
4. Register from mod setup with `customEntities.extend({...})` (`CustomEntities.lua:48`). To change a vanilla item instead, add a handler keyed by its XML name to `event.entitySchemaLoadNamedItem`.
5. Verify: docs field by field (`docs.py search "<component>"`), then spawn with the debug console flow in [Troubleshooting](../technical-concepts/debugging.md). Drop-weight changes need a floor run; the weights above were source-reviewed, not measured.

## Minimal example

Condensed from the source-tested `NecroSkillDemo` recipe in [../../new-item.md](../../new-item.md) (mounted and console-spawned in the live game; damage/heal/pool numbers were only source-reviewed). Not re-run for this page.

```lua
-- mods/NecroSkillDemo/RingOfEmbers.lua
local customEntities = require "necro.game.data.CustomEntities"

customEntities.extend({
  template = customEntities.template.item(),
  name = "RingOfEmbers",                              -- -> NecroSkillDemo_RingOfEmbers
  components = {
    friendlyName = { name = "Ring of Embers" },
    itemHintLabel = { text = "Warmth follows you" },
    itemSlot = { name = "ring" },
    sprite = { texture = "mods/NecroSkillDemo/gfx/item_ring_of_embers.png", width = 24, height = 24 },
    itemPrice = { coins = 80, blood = 3 },
    itemAttackDamageIncrease = { increase = 1 },
    itemHealOnFirstPickup = { health = 1 },
    itemHealOnLevelChange = { health = 1 },
    itemPoolChest = { weights = { 2, 4 } },
    itemPoolPurpleChest = { weights = { 2, 4 } },
    itemPoolSecret = { weights = { 2, 4 } },
    itemPoolShop = { weights = { 10, 15 } },
  },
})
```

## Pitfalls and review checks

- **One table argument.** `customEntities.extend(parameters)` takes a single table (`CustomEntities.lua:48`), not `(name, template, components)`; the recipe records that wrong call shape as the first live-test failure.
- **No pool component means no random appearance.** A registered item is a valid prototype and can be spawned, but is not in a loot pool unless you add `itemPool*` or the chance `data`. Always check which route you used.
- **Timing matters.** `itemPools` runs before component merge; explicit pool components cannot derive other pools (see above). Adding a `data.chestChance` after the fact is not equivalent to adding an `itemPoolChest` component.
- **Template chance fields are cleared** (`CustomEntities.lua:75-82`); a template item's drop rates do not survive `extend`.
- **Weights are tier-indexed arrays.** `weights[tier] or weights[#weights] or 0` (above); one number is not a probability and the last value repeats forever. A zero or missing index excludes the tier.
- **`itemSlot.name` is an enum, not a label** (`docs: modules/necro.game.item.ItemSlot/#enum-Type`); misspell it and the item has no equip slot.
- **Component family confusion.** `SpellItemComponents` apply to spell items (cooldown, blood magic, upgrade), not to the spellcast; a `spellcast*` component belongs on a spell definition (see [Spells](spells.md)).
- **Removal and replacement.** Setting `components.foo = false` removes a component (documented in [Item lifecycle](../../item-lifecycle.md)); `modifier(definition, i)` runs last and may replace the definition.
- No exact drop probability was measured, and no new item-code run was recorded for this page.

## Open questions

- Which of the `ItemGeneration.Pool` keys are usable directly as component names beyond the chest/shop/urn set listed above: the enum has more entries than were read.
- Whether `data.slot`, `data.coinCost`, `data.hint` and `data.texture` (the older `commonItem.registerNamedItem` data shape) are fully interchangeable with the component form inside `extend`. `new-item.md` warns not to mix them without checking; this page did not settle it.
- The exact list `entityGenerator.removeMappingComponents` deletes was not read; only its call and the three explicitly nil'ed unlock fields are known.
- `itemPrice.blood` is described as a diamond price in [../../new-item.md](../../new-item.md) but was not cross-checked against the shop's coin conversion code here.

## Official-mod examples (v0.14.0 — static source review only)

- **Item randomization is opt-in (HyperRando).** `randomizeItems` defaults false; item hooks run at `common` seq 1 and `itemBans` seq 1000. Trait merging fires `entitySchemaLoadItem` in `pcall`, then clears some pickup effects and recombines name/hint words. **Caveat:** on that pcall failure it leaves `ev` modified, not restored. Item type lists are hand-coded; it never edits pools. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `docs: events/entitySchema/#event-entitySchemaLoadItem`, `#event-entitySchemaLoadNamedItem`, `#event-entitySchemaLoadSlotItem`; `docs: modules/necro.game.data.CustomEntities/`; `docs: modules/necro.game.item.ItemSlot/#enum-Type`; `docs: modules/necro.game.item.ItemGeneration/#enum-Pool`; `docs: components/necro.game.data.component.item.HealthItemComponents/`; `docs: components/necro.game.data.component.item.SpellItemComponents/`.
- Lua: `scripts/necro/game/data/EntityGenerator.lua:27-43, 192-200`; `scripts/necro/game/data/CustomEntities.lua:30-37, 48-110`; `scripts/necro/game/data/item/CommonSpellItem.lua:1-99`; `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:69-122`; `scripts/necro/game/item/ItemGeneration.lua:75-126, 216, 276-291`; `scripts/necro/game/item/ItemPickup.lua:94-118`; `scripts/necro/game/item/Inventory.lua:374-398, 748-756`; `scripts/necro/game/object/ObjectSelector.lua:60-76`; `scripts/necro/game/item/ItemSlot.lua:8-38`.
- Recipe/wiki: [New item recipe](../../new-item.md), [Item lifecycle](../../item-lifecycle.md); wiki `Items` (wiki-only: slot counts, shop price multipliers), https://necrodancer.miraheze.org/wiki/Items.
- Game log / observation: none for this page; the linked recipe records the earlier console spawn.
