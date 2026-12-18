# Recipe — add a new item

Target: **Synchrony v4.2.1-b5713**. Read [start-here.md](start-here.md) first (run `source.py where` first). Read scripting-contract.md before writing any handler. For the vocabulary behind this recipe (common vs internal items), the full lifecycle, and annotated create/query/transmute/destroy functions, see [item-lifecycle.md](item-lifecycle.md).

This recipe builds a **passive ring** from data-only components. It uses CustomEntities and built-in components; no per-frame code is needed. The code block below is the complete item script; write the file yourself (the examples/ folder was removed in v0.14.0, so the recipe is self-contained). **Status 2026-12-18:** an earlier copy of this shape (namespace `NecroSkillDemo`) mounted and registered in the live game, and the user spawned it with the Shift+F4 console; its hint and sprite were seen. Damage/heal/drop weights were source-reviewed, **not measured in play**.

## 1. Name and template

- The mod directory name and mod.json namespace must match (for example `NecroSkillDemo`).
- Pick a bare camelCase name, e.g. `RingOfEmbers`. `customEntities.extend` calls `validateAndPrefix`: a name without an underscore receives the `<namespace>_` prefix. The final entity ID is **`NecroSkillDemo_RingOfEmbers`**.
- Do not write the namespace manually unless your name already starts with it; a mismatching prefix raises `Invalid identifier ... (mod namespace is ...)`. See `scripts/system/mod/ScriptMetaInfo.lua:69-89`.
- Start with `customEntities.template.item()` for a new item; an existing XML item name can be passed as the optional template argument. `customEntities.extend` merges the template XML, your `data`, then your `components`. For items it clears the old XML chance fields before applying your data — so define drop pools explicitly (below).

## 2. Minimal working shape

**Check the call shape before writing.** Run `python scripts/source.py sig customEntities`. The result includes:
`scripts/necro/game/data/CustomEntities.lua:48: function customEntities.extend(parameters)`.
It takes **one table argument** — not three arguments and not `(name, template, components)`. Use the single table form in the snippet. Read the parameter fields at lines 48-58 if the manual page body is empty. This was the exact error in the first independent acceptance test.

```lua
-- File: mods/NecroSkillDemo/RingOfEmbers.lua
local customEntities = require "necro.game.data.CustomEntities"

local MOD_NAMESPACE = "NecroSkillDemo"
local ITEM_NAME = "RingOfEmbers"
local ENTITY_NAME = MOD_NAMESPACE .. "_" .. ITEM_NAME

customEntities.extend({
	template = customEntities.template.item(),
	name = ITEM_NAME,
	components = {
		friendlyName = { name = "Ring of Embers" },
		itemHintLabel = { text = "Warmth follows you" },
		itemSlot = { name = "ring" },
		sprite = {
			texture = "mods/" .. MOD_NAMESPACE .. "/gfx/item_ring_of_embers.png",
			width = 24,
			height = 24,
		},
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

print("NecroSkillDemo: registered " .. ENTITY_NAME)
```

And a minimal `mod.json` in the mod folder (the namespace must match the folder name):

```json
{
  "namespace": "NecroSkillDemo",
  "name": "NecroSkillDemo",
  "displayName": "NecroDancer Skill Demo: Ring of Embers",
  "version": "1.0.0",
  "synchronyVersion": "4.2.1",
  "description": "A tiny new-item example for the necrodancer-modding skill.",
  "author": "NecroSkillDemo",
  "dependencies": [],
  "api": { "scriptPath": "" },
  "tags": []
}
```

- Look up each component and its fields before changing a value: `docs.py search "itemAttackDamageIncrease"` or `docs.py show "components/necro.game.data.component.item.HealthItemComponents/"`.
- Components used above are from the real dump: HealthItemComponents/itemHealOnFirstPickup & itemHealOnLevelChange (`scripts/necro/game/data/component/item/HealthItemComponents.lua:9-35`), health implementation (`scripts/necro/game/item/HealthItem.lua:132-163`), and damage increase (search `itemAttackDamageIncrease` in `scripts/necro/game/data/item/`).
- `itemSlot.name` is a slot enum, **not a display label**. `ring` is one of the slots in `scripts/necro/game/item/ItemSlot.lua:8-38`. Valid values include action, body, bomb, feet, head, misc, ring, shield, shovel, spell, torch, weapon, and others in that enum.
- `itemPrice = {coins=80, blood=3}` is the shop price; `blood` is the diamond price. Do not invent fields — search the item component docs.
- The texture path is a **game resource path**, not a Windows file path. It is `mods/<namespace>/gfx/...`. 24x24 PNG is the native item size; RGBA with transparent background is normally expected for an item. Create your own 24x24 RGBA PNG at that relative path inside the mod folder (the old example art is not shipped in v0.14.0).

If you prefer the older data-table entry style, `commonItem.registerNamedItem(name, data)` exists at `scripts/necro/game/data/item/CommonItem.lua:74-88` and merges fields such as data.slot, data.hint, data.texture, data.coinCost. Do not mix it with CustomEntities' data table without checking. This recipe uses `customEntities.extend` + components, where the explicit `itemSlot`, `sprite` and `itemPrice` components above are the direct form.

## 3. Add it to loot pools

An item with no pool is a valid entity but will not randomly appear. Components drive pool membership in this snapshot. See the selection code in `scripts/necro/game/item/ItemGeneration.lua`.

- The pool components are fields in `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:69-122` (level-generation components, not under item/). The common ones are `itemPoolChest`, `itemPoolLockedChest`, `itemPoolShop`, `itemPoolLockedShop`, `itemPoolUrn`, `itemPoolSecret`, `itemPoolPurpleChest`, `itemPoolBlackChest`, `itemPoolRedChest`; the rest are in the enum `ItemGeneration.Pool` and the component file. Each takes `{ weights = { ... } }`.
- Their weights are **tier-indexed arrays**. At generation the tier is
  `currentLevel.getFloor() + (currentLevel.getDepth() > 1 and 1 or 0) + (ev.levelBonus or 0)`
  (ItemGeneration.lua:216), and the weight is `weights[tier] or weights[#weights] or 0` (L276-291). The last element is reused beyond the array; a 0 (or missing) value excludes that tier. Use at least a couple of entries, e.g. `{2,4}`, not a single probability-like number.
- **Two valid ways to add loot pools:**
  1. **XML-style chances in `data`** — e.g. `data = { chestChance = "1|5|15", shopChance = "0|20" }` from Marukyu’s generic-template example. `CustomEntities.extend` clears the *template’s* old chance fields (`CustomEntities.lua:75-82`) and then merges your `data` (`:84-86`) before generating the item. The `itemPools` handler reads these strings into weighted `itemPool*` components (`ItemGeneration.lua:75-98`); with `chestChance`/`lockedChestChance` it also derives `itemPoolSecret` (`:100-118`) plus a slot-dependent `itemPoolPurpleChest` / `itemPoolBlackChest` / `itemPoolRedChest` (`:120-126`). These derived pools depend only on the chest fields; use `shopChance` or explicit components for shops.
  2. **Direct `itemPool*` components** — as in the example below. These are merged *after* the `itemPools` handler has run, so there is **no automatic derivation**: `itemPoolChest` does not imply the other pools; declare every pool you actually want.
- Details and all annotated item functions: [item-lifecycle.md](item-lifecycle.md) §2 and §5. A quick playtest does not need a random drop: use the debug console spawn command in troubleshooting.md.
- Pool weights are not probabilities; they are relative weights among eligible items. Do not claim a drop rate from reading one weight.

## 4. Install, enable, verify (the happy path)

1. **Preflight the files, not a mock test.** Re-read the changed Lua. Check `mod.json` parses; directory namespace matches; resource path is a game path. Check each call against `source.py sig` and each field against docs/source. A data-only item does not need `luaparser`/`lupa`/mock frameworks or pip installs.
2. **Install into the real live mods folder by default** when the user asked for a working mod (not merely a document):

   ```text
   python scripts/source.py where          # FIRST: prints the live mods root it will use
   python scripts/install_mod.py deliverable/NecroSkillDemo --dry-run
   python scripts/install_mod.py deliverable/NecroSkillDemo
   ```

   `install_mod.py` refuses to overwrite different existing content. After permission, `--force` first renames the old install to a timestamped backup. `--dry-run` prints the paths without changing anything. After copying, the folder is `<live mods>/<Namespace>/`; do not nest it inside another folder. If the user explicitly says “deliverable only”, skip this step and say so.
3. **Enable it in the game UI:** Customize → Mods → find it → enable (accept any normal warning) → close/apply the menu. A newly copied folder needs the in-game list refreshed; restart the game if it does not appear. Do **not** hand-edit `userconfig.json` to enable a mod (that experiment loaded, then unmounted it during our investigation); the menu path is the reliable one.
4. **Read the log for the proof of load:** `python scripts/tail_log.py --lines 40 --pattern "NecroSkillDemo|error|Error" --timeout 60`. The script above should print `NecroSkillDemo: registered NecroSkillDemo_RingOfEmbers` after its mount line. `[MISSING]` or absent mount means it is not enabled/loaded; a traceback points at a loaded but failing script.
5. **Optional in-game spawn check (single-player):** enable the setting **Enable debug console** (ID `debugConsole.enabled`, default OFF), then press **Shift+F4** — hold Shift while pressing F4. F4 alone does not pass DebugKeys’ Shift gate (`scripts/necro/debug/DebugKeys.lua:66-90,172-179`). First use may warn that leaderboards are disabled; enter again. Type:

   ```lua
   spawn("NecroSkillDemo_RingOfEmbers", 1, 0)
   ```

   This uses relative x=+1,y=0 (`DebugCommands.lua:147-165`; console exposure `DebugEval.lua:48-59`). The console path worked in the 2026-12-18 acceptance. It proves the entity can spawn; it does not prove shop pricing/drop distribution.
6. **Observe the user-visible result and report honestly.** The earlier acceptance screenshot showed the ring sprite and its hint. Damage/heal fields and pool weights are source-reviewed unless actually measured. The screenshot, if any, is the proof; otherwise say source-reviewed, not game-tested. If real drops matter, test normal acquisition separately.
7. **Budget guard:** one edit → one save/reload (live-reload.md) or restart → one log look. If there is no new observation after two passes, or the same error repeats three times, stop and report; do not spin up more test harnesses.

## 5. Done checklist

- [ ] Directory name = mod.json namespace; `api.scriptPath` path matches the .lua location (`""` = mod root; otherwise a subfolder).
- [ ] The `customEntities.extend(parameters)` call passes **one table**; `source.py sig customEntities` was checked before writing. Table fields (`template`, `name`, `components`, ...) exist at `CustomEntities.lua:48-58`.
- [ ] Actual registered entity ID is `<namespace>_<name>`; no "Invalid identifier" error.
- [ ] Component names/fields match docs/Lua and the slot enum; no nil indexing errors.
- [ ] Sprite file exists at the exact resource path and the texture is correct; no path/absolute-path mistake.
- [ ] Every wanted pool has positive tier weights; no pool carries an old template chance by accident.
- [ ] Any new gameplay logic preserves multiplayer and replay determinism (snapshot state, game RNG, ordered iteration, in-turn mutation), unless the user explicitly waived it — see [the desync checklist](topics/technical-concepts/synchronization.md#desync-checklist--yukas-field-notes-2023-04-29).
- [ ] Log shows the print / no script error; if possible the item is observed in-game.
- [ ] State clearly which claims are source-reviewed and which are game-observed.

## 6. When you need new behavior

Start with existing components and events. If none fits, register an event handler (scripting-contract.md), e.g. use an entity-filtered event for one item rather than polling every frame. Search existing mods with `source.py search` (mods/) and docs event pages first. Prefer a small, reversible handler with a clear guard over copying an entire mod system. Any new gameplay logic must follow the **default determinism contract** in [synchronization.md](topics/technical-concepts/synchronization.md) unless the user explicitly waives it.

Useful docs entry points:
- `modules/necro.game.data.CustomEntities/` — template.item, extend, register.
- `components/necro.game.data.component.item.HealthItemComponents/` — health-related item components.
- `components/necro.game.data.component.item.OffensiveItemComponents/` — attack changes.
- `modules/necro.game.item.ItemGeneration/` — pools and weights.
- `events/entitySchema/#event-entitySchemaLoadItem` and `#event-entitySchemaLoadNamedItem` — schema-load events used by existing mods.

