---
topic: item-pools
title: Item pools
group: game-mechanics
coverage: covered
---
# Item pools

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How the game picks a random item from a weighted pool: the `itemPool*` components filled from item schema "chance" strings, the `ItemGeneration.choice` argument table and its ordered stages, the ban/progression/slot filters, the tier-indexed weights, deterministic seeding, seen counts and depletion limits. Related: [Item bans](../game-mechanics/item-bans.md), [Level generation](../game-mechanics/level-generation.md), [Items](../game-content/items.md), [New item](../../new-item.md), [Item lifecycle](../../item-lifecycle.md).

## Verified notes

- **Pools are components, filled at schema load.** `scripts/necro/game/item/ItemGeneration.lua` registers `event.entitySchemaLoadItem` with `"itemPools"` at `75-98`. It reads the schema fields `chestChance`, `lockedChestChance`, `shopChance`, `lockedShopChance` and `urnChance`, splits each string on `|` into a `weights` array (`75-98`), and writes it to `ev.entity["itemPool" .. capitalizeFirst(chanceType)]`. The docs' `itemPoolChest` description confirms the weights field shape `{...}` and lists its users: chests, mimics, urns, rat-trap rooms, the transmute spell, and the chance/pain/risk/pace/feast/fire shrines (docs component `itemPoolChest`). `storageGenerateItemPool` has `quantity = 1`, `chanceType = ''` and `levelBonus = 0` (docs).
- **Derived pools you did not set explicitly (source).** After the schema-loaded pools exist, `100-118` builds `itemPoolSecret` from the chest/locked-chest chance data; `120-127` copies `itemPoolChest` into the slot-specialised `itemPoolPurpleChest` when the item is a scroll or has `slot` spell/ring, into `itemPoolBlackChest` for `slot` weapon/body/feet/shield, and otherwise into `itemPoolRedChest`. So changing `itemPoolChest` also feeds those derived chest pools; the hand-authored `itemPool*` components are not independent. Docs separately describe `itemPoolVault` (picks among vault items, sorts by priority and takes the first unbanned, not a regular weighted pool), `itemPoolSecret` (blood shop, glass shop, conjurer, transmogrifier) and `itemPoolShop` (regular shops, super secret shops, thief).
- **Pool names.** `ItemGeneration.Pool` supplies the strings used by the `itemPool` argument and by the component suffix: `CHEST`→`itemPoolChest`, `RED_CHEST`, `PURPLE_CHEST`, `BLACK_CHEST`, `LOCKED_CHEST`, `SHOP`, `LOCKED_SHOP`, `URN`, `SECRET`, `FOOD`, `HEARTS`, `CRATE`, `WAR`, `UNCERTAINTY`, `ENCHANT` and `NEED` (docs module `necro.game.item.ItemGeneration`, enum `Pool`). `ItemGeneration.lua` also documents the flags `ON_PICKUP`=1, `ON_TANGIBLE`=2, `ON_FIXED_GEN`=4, `PREGEN_SHRINES`=8, `PREGEN_SHOPS`=16, `QueueType` `NORMAL`=1/`SPECIAL`=2, and the modes `CLASSIC`=11, `DEFAULT`=4, `RACING`=28, `DEFAULT_LEGACY`=20 (docs enum names).
- **The call contract.** `ItemGeneration.choice(args)` takes a `ChoiceArguments` table whose documented fields are `player?`, `banMask?`, `slot?`, `requiredComponents?`, `excludedComponents?`, `itemPool?` (a component name whose weighted field selects the pool), `chanceType?` (a compatibility alias, only built into the game's pools), `levelBonus?`, `chanceFunction?` (overrides `chanceType` and `levelBonus`), `seenCounts?`, `depletionLimit?`, `transmutedItem?`, `default?`, `usePendingItems?`, `markSeen?` (default true), `ignoreProgression?`, `randomPool?` and `result?`. It fires the `itemGenerate` event and returns `args.result` as an entity type or nil (source `203-207`). The deprecated helpers are `weightedChoice(channel, chanceType, levelBonus, slot, ...)` and `unweightedChoice(channel, slot, ...)` (`326-338`); prefer `choice`.
- **Ordered stages (source `26-32`).** The `itemGenerate` selector runs `initParameters`, `fixedOutcome`, `progression`, `initPool`, `generate`. The initial-parameters stage (`213-251`) sets `banMask` to `GENERATE_ITEM_POOL` by default; computes `level = getFloor() + (getDepth() > 1 and 1 or 0) + (levelBonus or 0)`; maps `chanceType` to a component name; seeds `requiredComponents` with `{'item', itemPool}` and appends `excludedComponents` as `'!' .. name`; uses `filterCommon` as the filter; sets `depletionLimit` from `args.depletionLimit`, else `currentLevel.getMode().itemDepletionLimit`, else 8; defaults `seenCounts` to `runSeenItems`; and derives a seed (`bitXor(bitAnd(hash32(cacheKey), 134217727), currentLevel.getSeed())`) unless one is supplied. The cache key is `joinedComponents | level | seed`. The progression stage (`257-274`) applies `itemUnlockable` entries of kind `ITEM_POOL` and `ITEM_POOL_EXCLUSION` (`152-168`).
- **Weights are tier-indexed.** `generateWeightedItemPool` (`276-291`) walks prototypes satisfying `requiredComponents`, reads `entity[weightComponent].weights`, takes `weights[tier] or weights[#weights] or 0`, and only includes items with a positive weight. It constructs a `randomPool.new(seed, itemTypes, itemWeights)`. The unweighted path (`293-301`) is separate. `initializeRandomPool` uses `itemPoolCache[cacheKey]` (`303-319`). `generateItem` then calls `entityGeneration.choice(ev)` (`320-324`).
- **Filters.** `filterCommon(item, args, player)` (`130-150`) rejects an item for a mismatched `slot`, for `bannedSlots`, for `isBanned(player, item, args.banMask)`, and a `transmutedItem` with the same name. `getSeenCounts` (`209`), `markSeen(entity, count)` (`355`), `getSeenCount(item)` (`359`), `checkSetting(condition)` (`365`) and `maybeMarkSeen(item, condition)` (`369`) are the seen-count helpers; `markSeen` is gated by the `markSeen` choice argument (default true).
- **Docs-only event note.** `events/inventory/#event-itemGenerate` exists and is the event `choice` fires; its full field list and ordering were not read. The `itemPools` schema-load handler and `itemGenerate` are different hooks: the first shapes the weight tables at load time, the second chooses per call.

## How to do it

1. **Ask for an item from an existing pool.** Require the module and pass a player, pool name, slot and optional modifiers. `local item = ItemGeneration.choice({ player = player, itemPool = ItemGeneration.Pool.CHEST, slot = "weapon" })`. Check for nil: not every pool yields a legal item for every slot.
2. **Reweight a pool you already know.** Follow the schema-loaded field of the relevant pool component (`itemPoolChest`, `itemPoolShop`, …). Weight index 1 is the first, lowest tier; `weights[tier] or weights[#weights]` makes the last element the fallback for deeper tiers. For example `weights = {10, 25, 30}` gives 10/25/30 at tiers 1/2/3+, and an explicit `0` at a tier is excluded rather than weighted. Do not add a new embedded `chanceType` string: `chanceType` is documented as compatible only with built-in pools. For a custom pool, supply a component name through `itemPool` (or `requiredComponents`) whose `weights` field your own component defines.
3. **Customise the search without editing pools.** `requiredComponents`, `excludedComponents`, `slot`, `levelBonus` and `chanceFunction` let you narrow candidates; `chanceFunction` overrides both `chanceType` and `levelBonus`. Set `banMask` explicitly if you want a ban flag other than `GENERATE_ITEM_POOL`. Pass `ignoreProgression = true` to bypass `itemUnlockable` filtering, `markSeen = false` when a preview roll must not consume seen counts, or `seed`/`seenCounts` for reproducible results (fields and source stages above).
4. **Do not reach for `weightedChoice`/`unweightedChoice`.** Both are deprecated (source `326-338`); `choice` is the path whose argument table and ordered stages the manual documents.
5. **Observe or replace the choice.** The `itemGenerate` event fires inside `choice` after the argument table has been processed (`203-207`); the docs' event page is the place to check fields and handler order before relying on `ev.result` in a handler.

## Minimal example

```lua
local ItemGeneration = require "necro.game.item.ItemGeneration"

-- Source-inferred, not run in-game: roll one chest-tier weapon for a player.
local function rollWeapon(player)
    local item = ItemGeneration.choice({
        player = player,
        itemPool = ItemGeneration.Pool.CHEST,
        slot = "weapon",
        levelBonus = 1,
        markSeen = false,
    })
    if not item then return nil end
    return item -- an entity type for entityGeneration.choice / spawn context
end
```

## Pitfalls and review checks

- **Tier index is 1-based.** `weights[tier] or weights[#weights] or 0` (`276-291`) means a table is indexed by `level`, not by item. An off-by-one in `levelBonus` silently shifts every tier. With `getDepth() > 1` the computed level also gets +1 (`213-251`).
- **The derived chest copies are the other half of the story.** If you edit `itemPoolChest` but a purple/black/red chest still behaves differently, read `100-127`: the schema-load handler derives those pools by slot. Editing only the derived component can be overwritten at schema load.
- **Same seed, same cache key.** `initializeRandomPool` caches by `joinedComponents | level | seed` (`303-319`), and the default seed is a function of that key and the level seed. Repeating identical calls is not a fresh roll; change `seed` (or the level) when a new roll is intended.
- **The default ban mask is generation-only.** `banMask` defaults to `GENERATE_ITEM_POOL` (`213-251`); a ban whose flag is only `PICKUP` or `EQUIP` matters after the roll, not to it. Pass the mask your feature actually needs, and see [Item bans](../game-mechanics/item-bans.md) for what `isBanned` does with it.
- **`chanceType` is not a custom-pool switch.** The manual describes it as a compatibility alias limited to built-in pools; `itemPool` names a component directly. `chanceFunction` replaces the `chanceType`/`levelBonus` calculation rather than adding to it.
- **Progression defaults are on.** `itemUnlockable` `ITEM_POOL`/`ITEM_POOL_EXCLUSION` filtering runs in the `progression` stage (`257-274`, `152-168`). A new item that should be rollable but never appears may be filtered here or by `filterCommon`'s slot/ban/transmute checks (`130-150`) — inspect both before changing RNG code.
- **Weights of zero vanish.** Only `weight > 0` candidates enter the pool (`276-291`), and `weights[#weights] or 0` fills missing tiers with 0. A truncated weights array does not mean "same as previous tier" — it means "last element applies".
- **Seen counts and depletion are not the whole story here.** `depletionLimit` defaults 8 and `markSeen` defaults true (`213-251`, docs), but the exact exclusion arithmetic was not read. Do not build an item-count guarantee on it without checking the relevant handlers in `ItemGeneration.lua`.

## Open questions

- No game run was performed; all claims are docs-declared or source-reviewed.
- The exact seen-count/depletion exclusion algorithm and the full `itemGenerate` event field list/handler order were not read.
- `itemPoolCache` invalidation rules were not traced; only that `initializeRandomPool` reads/writes it by `cacheKey`.
- The docs' `itemPoolVault`/`itemPoolSecret`/`itemPoolShop` descriptions were recorded, but their generator call sites were not read.
- The `itemPools` schema field conversion for all five chance strings, and `ItemGeneration.Flag`/`QueueType`/`Mode` consumers, were not traced beyond the definitions listed above.
- Whether custom component weights reached through `itemPool` go through the same tiered selection was inferred from the shared `generateWeightedItemPool` path, not exercised in a game.

## Sources read

- Docs: `modules/necro.game.item.ItemGeneration/` (`ChoiceArguments`, `Pool`, `Flag`, `QueueType`, `Mode`, function list); `events/inventory/#event-itemGenerate` (presence only); components `itemPoolChest`, `itemPoolVault`, `storageGenerateItemPool`.
- Lua: `scripts/necro/game/item/ItemGeneration.lua:26-32,71-127,130-168,203-251,257-324,326-369`.
- Signature cards: `ItemGeneration.choice` (line 203), `getSeenCounts` (209), `markSeen` (355), `getSeenCount` (359), `checkSetting` (365), `maybeMarkSeen` (369), `weightedChoice` (326), `unweightedChoice` (338).
- Related pages: [Item bans](../game-mechanics/item-bans.md), [Level generation](../game-mechanics/level-generation.md), [Items](../game-content/items.md), [New item](../../new-item.md), [Item lifecycle](../../item-lifecycle.md).
