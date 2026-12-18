---
topic: item-bans
title: Item bans
group: game-mechanics
coverage: covered
---
# Item bans

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

Item bans are bitmask restrictions on an item for a particular holder (normally a player). They stop pickup, use, loss, conversion or generation for reasons such as character abilities, modes, lobby upgrades and item components. This page covers the `ItemBan.Flag` bits, the composite `ItemBan.Type` values, the two filter selectors that compute a mask, the built-in component-driven sources, and the runtime helpers `getBanFlags`/`isBanned`. Related: [Item pools](../game-mechanics/item-pools.md), [Activation](../game-mechanics/activation.md), [Damage](../game-mechanics/damage.md), [Status effects](../game-mechanics/status-effects.md), [Characters](../game-content/characters.md).

## Verified notes

- **The model.** `ItemBan.lua` aliases `flagCheck = flag.check` at source line 75, defines the flag bits at `35-56`, and exposes three public functions: `getBanFlags(holder, item)` (`90-113`), `isBanned(holder, item, mask)` (`117-119`), and the internal `computeBanFlags` (`77-88`). `getBanFlags` resolves both arguments with `getEntityTypeName`/`getEntityPrototype`, returns `-1` if either prototype cannot be found, and caches the result in `flagCache[holder.name][item.name]`. `isBanned` runs `flagCheck(getBanFlags, mask or flag.PICKUP)`: **when `mask` is omitted the test is the `PICKUP` bit only.** The cache is cleared on `taggedSettingChanged` for `settings.Tag.ITEM_BAN` and on `ecsSchemaReloaded` (`233-238`).
- **Two ordered selectors compute the mask.** `computeBanFlags` builds `ev = {mask = 0, holder, item}`, fires `itemBanCheckTypeSelector` with `item.name`, then fires `itemBanCheckSelector` with `holder.name` (`77-88`). Their `.add` orders are: type — `globalBan`, `noBeatMode`, `ensembleMode`, `lobbyUpgrades`, `ability`; check — `component`, `type`, `undroppable`, `lobbyUpgrades`, `slot`, `initialInventory`, `ensemble`, `unbanComponent` (`17-33`). A handler reads and writes `ev.mask`, for example `ev.mask = ItemBan.Flag.mask(ev.mask, ItemBan.Flag.GENERATE_ITEM_POOL)` (source pattern at `RhythmMode.lua:59-72`).
- **Flag meanings (docs `ItemBan.Flag`).** The values below are the manual's table; the source defines the same numbered bits in `ItemBan.lua:35-56`.

| Flag | Value | Effect (docs description) |
| --- | ---: | --- |
| `PICKUP` | 1 | Prevents the player from picking up the item |
| `LOSS_DROP` | 2 | Prevents the item from being dropped by collecting another item in the same slot; if drop-banned items fill the slot, no more items of that slot can be picked up |
| `LOSS_SCATTER` | 4 | Prevents dropping via Scatter Trap |
| `LOSS_SELL` | 8 | Prevents selling to the Pawnbroker |
| `LOSS_SHRINE` | 16 | Prevents consumption by disarming shrines (Peace, Phasing) |
| `CONVERT_SHRINE` | 32 | Prevents change by conversion shrines (Rhythm, Glass) |
| `CONVERT_SPELL` | 64 | Prevents change by conversion spells (Need, Enchant) |
| `CONVERT_TRANSACTION` | 128 | Prevents change by transaction tiles (Transmogrifier) |
| `PICKUP_DEATH` | 256 | Kills the player when trying to pick up the item |
| `EQUIP` | 512 | Disallows equipping the item, preventing any events from being forwarded to it |
| `ACTIVATE` | 1024 | Disallows activating the item (action slot, spell, throw, etc.) |
| `SOUL_LINK` | 2048 | Prevents this item from being granted via Soul Links |
| `CHARACTER_SWITCH` | 4096 | Prevents this item from being carried over across player character changes |
| `GENERATE_ITEM_POOL` | 32768 | Removes the item from the common chest/shop/mimic/vault item pool |
| `GENERATE_CRATE` | 65536 | Removes the item from crate-specific drops (food, bombs) |
| `GENERATE_SHRINE_FIXED` | 131072 | Prevents granting by fixed-outcome shrines (e.g. War, Phasing, No Return) |
| `GENERATE_SHRINE_POOL` | 262144 | Prevents granting by flexible-outcome shrines (e.g. Chance, Sacrifice, Pain) |
| `GENERATE_SHRINE_DROP` | 524288 | Prevents the item from dropping from destroyed shrines |
| `GENERATE_LEVEL` | 1048576 | Prevents direct generation in the level (bomb, mouse-traps, potions) |
| `GENERATE_TRANSACTION` | 2097152 | Prevents spawning by transaction tiles (Transmogrifier, Conjurer) |

- **Composite `ItemBan.Type` values (docs).** `NONE`=0 (no restrictions); `GENERATION`=2916352 (don't generate in most loot pools but still allow fixed-outcome shrines — typically initial equipment or weak items); `GENERATION_ALL`=4161536 (don't generate under any circumstances — typically unusable items); `LOSS_ALL`=30 (don't lose under any circumstances); `USE_ALL`=5633 (don't allow use under any circumstances); `LOCK`=4167935 (disallow pickup, drop, scatter or replacement — typically irreplaceable equipment); `FULL`=4169217 (disallow pickup and don't generate — typically too powerful items). Source defines the masks at `ItemBan.lua:59-73`. **`LOCK` and `FULL` are not nested sets:** `LOCK` includes the loss and conversion bits but not `EQUIP`/`ACTIVATE`/`PICKUP_DEATH`; `FULL` includes `USE_ALL` and `SOUL_LINK` plus all generation bits but omits the `LOSS_*` and `CONVERT_*` bits. Pick the named type by intent, or compose bits, rather than treating `FULL` as “`LOCK` plus more”.
- **Built-in ban sources are components (docs `BanComponents`).** `inventoryCursedSlots` says which slots are cursed and which `banFlags` to apply (default `Type.LOCK`); `inventoryBannedItemSlots` applies slot-specific flags; `inventoryBannedItems` (`components` list) and `inventoryBannedItemTypes` (`types` map) ban listed components/item names; `inventoryUndroppableBan` has `requiredFlags` default `GENERATE_ITEM_POOL` and `addedFlags` default `PICKUP`; `inventoryUnbannedItems` removes a ban by component; `itemCollectorBannedPickupDamage` gives `damage` 999 of `damage.Type.SUICIDE` (with `killerName` 0); `itemGlobalBan` has `banFlags` default `Type.FULL`; there is an `itemNonRemovable` component; and per-character/mode components such as `itemBanAria`, `itemBanCoda`, `itemBanDorian`, `itemBanEli`, `itemBanDiamond`, `itemBanMelody`, `itemBanMary`, `itemBanTempo` and `itemBanEnsembleMode` (plus matching `shrineBan*` components) supply the built-in rules.
- **Where the flags are enforced (source).** `objectTryCollectItem` order `itemBanDamage` (`123-136`) handles banned-pickup damage and order `itemBans` (`137-143`) turns a `PICKUP` ban into `itemPickup.Result.NONE` unless `ev.ignoreBans`; `inventoryCheckEquip` turns `EQUIP` into `ev.equip = false` (`144-150`). Mask-building handlers in `ItemBan.lua` cover `inventoryBannedItems` (`151-160`), `inventoryBannedItemTypes` (`161-170`), `itemNonRemovable` (`171-176`), `itemGlobalBan` (`177-182`), `inventoryUndroppableBan` (only when the mask includes `requiredFlags`, for items with no `itemSlot` or `misc` and not ensemble; `183-190`), `inventoryCursedSlots` (`191-200`), `inventoryBannedItemSlots` (`201-214`), `initialInventory` unmask (`215-222`), and `inventoryUnbannedItems` (`223-232`).
- **Docs hooks.** `events/inventory/#event-itemBanCheck` and `events/inventory/#event-itemBanCheckType` exist; the source selector calls pass the item name and holder name as the selector key (above). The docs page was used only to confirm the event names; field descriptions were not extracted.

## How to do it

1. **Read the current mask** before deciding: `local flags = ItemBan.getBanFlags(holder, item)`. Test one bit by checking `flags` against the value in the table (for example `band`/bitwise and with `ItemBan.Flag.PICKUP`), or use `ItemBan.isBanned(holder, item, ItemBan.Flag.PICKUP)` for a single-bit predicate. Remember `isBanned` with no mask tests pickup only (`117-119`).
2. **Add a conditional ban** by registering an `itemBanCheckType` handler with a filter that identifies your items (the source example uses the built-in `itemBanRhythmless` filter), and OR your flag into `ev.mask`. Keep the `order` consistent with the selector lists above; the type selector runs before the holder selector (`77-88`). A `itemBanCheck` handler receives the holder's name as selector key and is the place for character- or mode-wide rules.
3. **Use a data-only ban for characters.** Put `itemBanXxx`/`itemGlobalBan`-style components on the holder, or use `inventoryBannedItems` / `inventoryBannedItemTypes` / `inventoryBannedItemSlots` on the inventory. These are read by the `component`, `type` and `slot` handlers (`151-214`), so you do not need a new Lua hook for the common cases.
4. **Ban only from generation** when you want the item to remain obtainable by other routes: use `GENERATE_ITEM_POOL` (the flag checked by `ItemGeneration.filterCommon` via `isBanned(player, item, args.banMask)`; see [Item pools](../game-mechanics/item-pools.md)). `ItemGeneration` defaults `banMask` to `GENERATE_ITEM_POOL`, so generation and pickup bans are independent.
5. **Let the built-in enforcement run.** The pickup path checks `PICKUP` and the equip path checks `EQUIP` as above. If you set only a loss/conversion bit, expect the corresponding system (drop, sell, shrine, spell, transaction) to consult it; do not infer those call sites from this page.

## Minimal example

```lua
local ItemBan = require "necro.game.item.ItemBan"

-- Source-derived pattern (scripts/necro/game/data/modifier/RhythmMode.lua:59-72):
-- add GENERATE_ITEM_POOL to items matched by a filter whenever this handler is selected.
event.itemBanCheckType.add("myModNoBeatBan", { filter = "itemBanRhythmless" }, function(ev)
    ev.mask = ItemBan.Flag.mask(ev.mask, ItemBan.Flag.GENERATE_ITEM_POOL)
end)

-- Source-documented check (ItemBan.lua:90-119): get a mask, or test one bit.
local flags = ItemBan.getBanFlags(player, item)
local cannotPickUp = ItemBan.isBanned(player, item, ItemBan.Flag.PICKUP)
```

## Pitfalls and review checks

- **Use instances, not raw names, at call sites.** `getBanFlags` resolves both sides through `getEntityTypeName`/`getEntityPrototype` and returns `-1` for a missing prototype (`90-113`). Passing something that is not an entity/prototype can therefore make every bit test look set; verify `flags >= 0` before using the mask.
- **Omitted mask = `PICKUP`.** `isBanned(holder, item)` is not “any ban”: `mask` defaults to `ItemBan.Flag.PICKUP` (`117-119`). Pass the bit you mean.
- **Masks are cached.** `flagCache[holder.name][item.name]` caches per holder/item and is cleared only on `settings.Tag.ITEM_BAN` changes or schema reload (`90-113, `233-238`). A handler that depends on mutable state other than those settings may return stale results.
- **Selector order matters.** Type-level handlers (`globalBan`, `noBeatMode`, `ensembleMode`, `lobbyUpgrades`, `ability`) run before the holder-level chain (`component`, `type`, `undroppable`, `lobbyUpgrades`, `slot`, `initialInventory`, `ensemble`, `unbanComponent`). If your handler must override or be overridden, choose the order slot deliberately (`17-33`).
- **`LOCK` ≠ `FULL`.** They cover different flag sets (above); using `FULL` where you mean `LOCK` will also disable pickup-death and use, and may omit loss/conversion protection. Read the numeric values or the docs descriptions rather than assuming a hierarchy.
- **`ignoreBans` is a pickup-path escape hatch.** The `objectTryCollectItem` `itemBans` handler skips enforcement when `ev.ignoreBans` is set (`137-143`); an automated pickup that sets it bypasses your ban. Likewise `inventoryUnbannedItems` removes `component` bans (`223-232`).
- **Pickup death is a damage effect.** `itemCollectorBannedPickupDamage` defaults to `999` `damage.Type.SUICIDE` with `killerName` `0` (docs); a `PICKUP_DEATH` ban should be reviewed together with [Damage](../game-mechanics/damage.md) and killer-credit rules.
- **Generation bans are not pickup bans.** `GENERATE_ITEM_POOL` only removes the item from the generation pool; the item can still be picked up if it exists. Add `PICKUP` or an appropriate type when that is the intent.

## Open questions

- No game run was performed; all statements are docs-declared or source-reviewed.
- The docs pages for `event.itemBanCheck`/`event.itemBanCheckType` were used only for names; field-level docs and their full handler order tables were not read (the `.add` orders here come from `ItemBan.lua:17-33`).
- The enforcement call sites for `LOSS_*`, `CONVERT_*`, `SOUL_LINK`, `CHARACTER_SWITCH` other than those named above were not traced.
- `getBanFlags`'s return of `-1` for missing prototypes was read in source; the observable in-game result of that value in every consumer was not tested.
- The `itemBan*` built-in component table names listed are examples from the docs index, not an exhaustive audited list.
- Wiki's item-ban prose was not used as API evidence.

## Sources read

- Docs: `modules/necro.game.item.ItemBan/` (full module page, enums `Flag` and `Type`); `components/necro.game.data.component.item.BanComponents/` (component list and defaults); `events/inventory/#event-itemBanCheck` and `#event-itemBanCheckType` (names only).
- Lua: `scripts/necro/game/item/ItemBan.lua:17-33,35-56,59-73,77-88,90-113,117-119,123-150,151-232,233-238`; `scripts/necro/game/data/modifier/RhythmMode.lua:59-72` (handler pattern); `scripts/necro/game/item/ItemGeneration.lua` `filterCommon` (`130-150`) and `banMask` defaults (`213-251`) via the item-pools research.
- Signature cards: `ItemBan.getBanFlags` (line 90), `ItemBan.isBanned` (line 117).
- Related pages: [Item pools](../game-mechanics/item-pools.md), [Activation](../game-mechanics/activation.md), [Damage](../game-mechanics/damage.md), [Status effects](../game-mechanics/status-effects.md), [Characters](../game-content/characters.md).
