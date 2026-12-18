# Items — lifecycle, schema hooks, and annotated APIs

**Snapshot:** Synchrony **v4.2.1-b5713** (2026-12-18). **Source:** Marukyu (NecroDancer developer), “User:Marukyu/Sandbox/Modding:Items”, supplied as `Modding-Items.txt` on 2026-12-18. This is a distilled copy, not a verbatim dump; “guide L…” refers to lines in the supplied text. Function names, signatures, and implementation notes below were re-checked against the local docs and dump. Runtime claims are **source-reviewed**, not newly play-tested.

Use [new-item.md](new-item.md) for the worked recipe. This file explains what an item is, how it is registered and moved between the world and a holder, and what each helper function means.

## 1. Two things called “item”

- **Common item** — the gameplay item: a floating sprite on a tile, transferred to the inventory HUD, with the `itemCommon` component. These are the collectible items referred to by “item” in normal discussion (guide L28–33).
- **Internal item** — an implementation detail: the `item` component can attach event-driven status effects to a character without dynamically registering components/handlers on the character. Examples in the guide: No Return Mode damage tile, deployed Rat Familiar, Shrine of Rhythm missed-beat damage. Usually no HUD entry, pickup sound/animation, or gameplay drop; exempt from item bans. Do not assume every `item` entity is a collectible common item (guide L35–40).

## 2. Registering an item with CustomEntities

`customEntities.extend(parameters)` takes **one table** (`scripts/necro/game/data/CustomEntities.lua:48-110`). Start from `customEntities.template.item()` for a generic item, or pass a base-game XML item name to inherit it.

```lua
-- Shape from Marukyu (guide L48–71), condensed.
customEntities.extend({
	template = customEntities.template.item(),      -- generic: item() takes no argument
	name = "MyMod_RingMiner",                       -- entity name for object.spawn()
	data = {
		flyaway = "Miner's Ring",                     -- pickup name
		hint = "+1 dig",                               -- proximity hint
		slot = "ring",                                 -- same slot names as necrodancer.xml
		chestChance = "1|5|15",                       -- pipe-separated tier weights
		shopChance = "0|20",                           -- same syntax as necrodancer.xml
	},
	components = {
		itemDigStrengthIncrease = { increase = 1 },   -- active while equipped
		sprite = { texture = "mods/MyMod/ring_miner.png", width = 24, height = 24 },
	},
	modifier = function(entity, index)
		-- Receives the full generated definition and 1-based variant index (e.g. Uncertain variants).
		-- Mutate entity in place; optionally return a replacement table.
		print(entity)
	end,
})
```

### `data` vs `components` vs `modifier`

- `data` fields are attributes from necrodancer.xml’s `<items>` section, translated into components by the item generator (guide L72–74; `EntityGenerator.lua:192-199`). They can also override fields inherited from a template.
- `components` is a component-name → field-table map merged **non-destructively** into the generated definition. An empty `{}` adds a component with defaults. Setting a top-level component key to `false` removes it — e.g. `components.itemBanHealthlocked = false` removes the template’s health-lock ban (this is not a field assignment). See guide L76, 95–96; merge at `CustomEntities.lua:102-104`.
- `modifier(entity, index)` is the last post-processing hook. `index` is the **1-based variant index**, e.g. variants such as Uncertain rings/weapons (guide L78; `CustomEntities.lua:106`). The source uses a returned truthy value as the replacement definition; returning nothing keeps the mutated `entity`.
- Bare generic items have no slot or gameplay effect until you add them. A generic item without bans can be picked up by any character (guide L72).
- Inherited template: `template = customEntities.template.item("food_1")`; the argument must be a valid tag in necrodancer.xml’s `<items>` section. Then `data` overrides base attributes (for example `isStackable = true`, `quantity = 2`) and `components` can add `itemConsumeOnIncomingDamage = {}` (guide L80–106).

### Chances in `data` are real — and behave differently from component overrides

`CustomEntities.extend` clears the *template’s* old `chestChance`, `shopChance`, `lockedChestChance`, `lockedShopChance`, and `urnChance` fields (`CustomEntities.lua:75-82`), then merges your `parameters.data` (`:84-86`) before generating the item (`:91`). Therefore:

- **`data.chestChance = "1|5|15"` etc. works.** The `itemPools` schema event reads these strings into `itemPool*` components with `weights` (`scripts/necro/game/item/ItemGeneration.lua:75-98`).
- With `data.chestChance` / `lockedChestChance`, the same event also derives `itemPoolSecret` (`:100-118`) and a slot-dependent `itemPoolPurpleChest` (spell/ring/scroll), `itemPoolBlackChest` (weapon/body/feet/shield), or `itemPoolRedChest` (`:120-126`).
- If you instead set `components.itemPoolChest` etc. directly, that merge happens **after** the itemPools handler; the automatic derivations do not run. Declare all desired pools yourself. Do not assume a component-level `itemPoolChest` fills the other pools.
- Do not confuse a weight array with a probability: each position is a dungeon tier, and the last value repeats (see [new-item.md](new-item.md) §3).

## 3. Modifying existing items

### One named item — `event.entitySchemaLoadNamedItem`

The selection `key` is the item’s XML name (not its display name). Use `sequence = 1` to run after the base-game handler. `ev.entity` is the generated definition; setting a component to `false` removes it (guide L111–121).

```lua
event.entitySchemaLoadNamedItem.add("modifyBootsOfDigStrength", {
	key = "feet_boots_strength", -- Boots of Strength XML name
	sequence = 1,
}, function(ev)
	ev.entity.itemAttackDamageIncrease = false
	ev.entity.itemDigStrengthIncrease = { increase = 1 }
end)
```

### All items — `event.entitySchemaLoadItem`

This runs for every item type. Filter yourself using `ev.entity`, `ev.data`, or `ev.flags`; use an `order` after most base handlers (`"overrides"`) when you want the final assembled fields (guide L122–139). For example the guide doubles all food healing when `ev.flags.isFood` and `ev.entity.consumableHeal.health` exist. See also the schema pipeline in [scripting-contract.md](scripting-contract.md).

## 4. Behaviour: the item lifecycle

1. **Dropped.** An item initially lies on a tile as a visible floating sprite. Walking into it can collect it (guide L140–144).
2. **Pickup is automatic and twice-checked per turn.** An entity with `itemCollector` on a tile containing an `item` triggers pickup. The code uses an `event.frame` handler called with `ev.preAI`: the first pass (after player action, before traps/enemies) is limited to one item per holder on that tile; the later pass can collect several (`scripts/necro/game/item/ItemPickup.lua:104-118`; guide L143–144).
3. **In inventory.** Collected item IDs are appended to `holder.inventory.items` and also to `holder.inventory.itemSlots[slot]` when the item has `itemSlot`. `item.dropped = false`; `item.holder = holder.id`. It becomes intangible, so it is not in the object map (guide L146).
4. **Dropping.** `item.dropped = true`, `item.holder = 0`. `item.suppressPickup = true` prevents immediate re-collection until no `itemCollector` occupies its tile (`ItemPickup.lua:94-102`); this lets a player swap items without instantly picking up the old one. It is also invisible to avoid obscuring sprites and protected from explosions (guide L148).
5. **Equipped is not the same as carried.** An inventory item alone does not receive/forward the holder’s `holder*` events. Propagated events reach `holder.equipment.items` (`scripts/necro/game/object/ObjectSelector.lua:60-76`), normally a subset of `inventory.items`. Collection by an entity with `itemUser` auto-equips via `Inventory.updateEquipment` (`Inventory.lua:436-444`); `itemBan.Flag.EQUIP` can block auto-equip, and `itemSlotUser` restricts which slots auto-equip.
6. Check `item.equipped` to know whether an item is actually active: the `inventoryEquipItem`/`inventoryUnequipItem` handlers set it true/false (`Inventory.lua:748-756`). `equipment.items` is inserted/removed by `inventory.equip`/`unequip` (`:374-398`).

## 5. Annotated item functions (22)

**Call comments below are a synthesis of Marukyu’s tables plus the actual v4.2.1-b5713 definitions.** Names use the manual’s capitalized module aliases; the dump defines lowercase locals (`object`, `inventory`, `itemPickup`, `objectMap`). Require the same module paths and assign whatever local name you like. `Entity?` means nil on failure/no result.

### Create

- **`Object.spawn(objectType, x, y, attributes): Entity`** — spawn a dropped item/entity on a tile and return the live reference. **No item-ban check.** (`scripts/necro/game/object/Object.lua:88-99`; guide L162–164.)
- **`Object.clone(entity, attributes): Entity`** — duplicate an item including instance state such as stack size or spell cooldown. A clone of a held item is dropped at the holder’s position. Cloning a holder clones held items into the new holder’s inventory. (`Object.lua:148-153`; guide L164.)
- **`Inventory.add(item, holder)`** — add an **existing** item entity to the holder’s inventory; surplus is dropped when full. **No ban check.** (`scripts/necro/game/item/Inventory.lua:254-259`; guide L165.)
- **`Inventory.grant(itemType, holder): Entity?`** — spawn a new item **by type name** and add it to the inventory; surplus is dropped. No ban check; invalid type returns nil. (`Inventory.lua:261-283`; guide L166.)
- **`Inventory.grantIfUncursed(itemType, holder, gainBanMask, lossBanMask): Entity?`** — like `grant`, but checks item bans and slot-replace eligibility; returns nil instead of spawning if forbidden. (`Inventory.lua:299-313`; guide L167.)
- **`Inventory.replace(item, holder): Entity?`** — `item` may be an existing reference or a type-name string. Adds it and **destroys** existing items if the slot is full (unlike `add`/`grant`, which drop surplus). (`Inventory.lua:285-297`; guide L168.)
- **`Inventory.replaceIfUncursed(itemType, holder, gainBanMask, lossBanMask): Entity?`** — the banned-aware variant; takes a type name. (`Inventory.lua:315-317`; guide L169.)
- **`ItemPickup.tryCollect(item, holder, silent, count): ItemPickup.Result`** — run the normal pickup pipeline on an **existing reference** (sounds/animation unless silent). Does nothing if `item.suppressPickup`, not dropped, already held, or blocked by the holder’s pickup ban etc. The return is an enum, **not a boolean**: `ItemPickup.Result.FAILURE = -1`, `NONE = 0`, `SUCCESS = 1` (`ItemPickup.lua:29-46`; guide L170).
- **`ItemPickup.noisyGrant(itemName, holder): Entity?`** — spawn a new item by type name and add it with pickup sound/animation; no ban check. (`ItemPickup.lua:64-70`; guide L171.)

### Query

- **`Map.firstWithComponent(x, y, component): Entity?`** — first entity at that tile having the component; for common dropped items pass `"itemCommon"`, not `"item"` (internal items also have `item`). Returns nil when none. (`scripts/necro/game/object/Map.lua:146-152`; guide L175.)
- **`Map.allWithComponent(x, y, component): Entity[]`** — every matching entity at the tile; empty list if none. (`Map.lua:176-184`; guide L176.)
- **`Inventory.getItems(holder): Entity[]`** — all items in the holder’s inventory; empty list if no inventory. (`Inventory.lua:512-514`; guide L177.)
- **`Inventory.getItemInSlot(holder, slot, index): Entity?`** — item in that slot; `index` defaults to 1; nil if missing/no inventory. (`Inventory.lua:558-562`; guide L178.)
- **`Inventory.getItemsInSlot(holder, slot): Entity[]`** — all items in that slot; empty list if none. (`Inventory.lua:554-556`; guide L179.)

### Transmute

- **`Object.convert(entity, targetType, attributes)`** — convert the entity in place. Use this ordinarily; while a turn/level event is being processed the request is queued and drained at its end (`Object.lua:17,43-54,197-203,435-451`). The manual recommends `convert` over the immediate variant whenever an event is running on the entity. (guide L183.)
- **`Object.convertImmediately(entity, targetType, attributes)`** — force conversion now. **Not safe while any event is running on the converted entity** (manual; `Object.lua:201-203`; guide L184). After it returns, re-read components before accessing their fields.
- **`SpellTransmute.transmuteItem(args): SpellTransmute.Result`** — run the full Transmute Spell pipeline: fires `event.spellTransmute`, chooses a target (or deletes if no target), can change `suppressPickup`, then converts via `object.convert`. `args.item` is required. It is **not** a thin alias for `Object.convert`; use the latter for a direct type swap. (`scripts/necro/game/spell/SpellTransmute.lua:18-26,58-79`; guide L185.) The event docs warn that handlers after `convertItem` must assume the item no longer matches their filters.

### Lose or destroy

- **`Object.kill(entity, killer, killerName, damageType, silent)`** — destroy with a death event; removes it from inventory/equipment first when held. `killer` identifies responsibility and lets mods veto that death. For quiet cleanup without death semantics use `Object.delete(entity)`. (`Object.lua:126-138`; guide L189.)
- **`Object.lazyDelete(entity)`** — queue deletion for later (manual: on the next `event.frame` call) so you do not invalidate an item from inside its own handler; later handlers finish with the item still present. (`Object.lua:158-162`; guide L190.)
- **`Inventory.drop(item, x, y): boolean`** — drop a held reference; defaults to the holder’s position. Returns true only if a drop event was fired (false if the item has no holder). (`Inventory.lua:335-352`; guide L191.)
- **`Inventory.dropSlot(holder, slot, keepItems)`** — drop every item in one slot. `keepItems` retains that many (the newest; the oldest/least-recently-picked-up are dropped first). Default keeps none. (`Inventory.lua:360-368`; guide L192.)
- **`Inventory.scatter(holder, offsets, collisionMask, banFlags): integer`** — drop all inventory items around the holder using an offset list and collision mask; with `banFlags`, items the holder is banned for are retained. Returns how many were dropped. If the offsets run out, leftovers are still dropped at `offsets[1]` without another collision test (`Inventory.lua:453-500`). (guide L193.)

## 6. Quick pre-write checks

- Match the verb to the argument: `Inventory.add(itemRef, holder)` vs `Inventory.grant(typeName, holder)`; `ItemPickup.tryCollect(itemRef, ...)` vs `ItemPickup.noisyGrant(typeName, ...)`. `Inventory.replace` accepts either.
- Do not add `itemCommon` to internal/status helpers; and do not query world items with `"item"` alone if you mean collectibles.
- If a definition changes at runtime: component sets are static; use schema-time registration for new components and events for conditional behavior. For item events, handlers only reach equipped items through `equipment.items`.
- For exact arity use `source.py sig <name>`; for full parameter text use `docs.py show <module>/`. Marukyu’s guide has no full parameter lists for most functions — this section adds those where the docs/source make them certain.
- **Attribution:** Marukyu, NecroDancer developer, “User:Marukyu/Sandbox/Modding:Items”. Provided 2026-12-18. Summary + annotations written for this skill; guide text is not bundled. Source verification target is this snapshot only.