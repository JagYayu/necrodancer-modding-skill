# Source map — where the answers live

Paths below are **relative to the dump root** (get it from `source.py where`; paths are auto-discovered per machine — no machine path is stored in this reference). Do not walk thousands of files by hand: use `source.py search` then `show`.

The dump is ~1,066 script files (5.9 MB) and 1,466 mod files (19.7 MB), plus data/assets. It has no C++ engine source; `api/` has only binding headers.

## Top-level map

- `scripts/necro/game/data/` — XML-like entity schemas, generated/serialized data definitions, **item definitions** under `data/item/`; **item components** under `data/component/item/`; `CustomEntities.lua`, `EntityGenerator.lua` live directly here.
- `scripts/necro/game/data/component/level/LevelGenerationComponents.lua:69-122` — the item pool weight components (`itemPoolChest`, `itemPoolShop`, `itemPoolSecret`, etc.). Despite the name, these are not located under `data/component/item/`; docs search for `itemPoolChest` returns this page.
- `scripts/necro/game/item/` — runtime behavior modules for items: `Inventory.lua`, `ItemGeneration.lua`, `ItemPickup.lua`, `HealthItem.lua`, `Weapon.lua`, `ItemSlot.lua`, `SpellItem.lua`, `PriceTag.lua` and more.
- `scripts/necro/game/` — gameplay systems (rules, enemies, level, objects).
- `scripts/necro/debug/` — debug commands and keys. `DebugCommands.lua`, `DebugKeys.lua`, `DebugEval.lua`.
- `scripts/system/mod/` — mod loading: `ModScriptProvider.lua`, `ScriptMetaInfo.lua`, etc. `scripts/necro/mod/ModTemplate.lua` — New Mod template/what it writes.
- `scripts/core/`, `scripts/system/` — engine-facing support, utilities, settings.
- `mods/` — bundled example mods. The Sync mod is huge (691 files); `mods/CryptArena/` has small custom items. Real mods from the user's install are in the mods directory shown by `source.py where` (different from the dump's mods).
- `config.json` — config values such as the default script path.

## New-item path (verified spine)

| Step | What to read |
|---|---|
| Mod loads and finds scripts | `scripts/system/mod/ModScriptProvider.lua:168-190` (`api.scriptPath` or default); `list` 130-148; autoLoad 75-93. `ScriptLoader.loadAll` 427-436,472-489. |
| Validate a new name | `scripts/system/mod/ScriptMetaInfo.lua:69-89` — auto namespace prefix / Invalid identifier error. |
| Register a custom item | `scripts/necro/game/data/CustomEntities.lua`: template.item :30-37; extend :48-110; register :112-128; entitySchemaGenerate hook :130-134. |
| Build entity from template | `scripts/necro/game/data/EntityGenerator.lua`: itemLoadSelector order 27-43; makeParams/generateItem 145-200. |
| Build an item via CommonItem helpers | `scripts/necro/game/data/item/CommonItem.lua`: registerNamedItem 74-88; basicComponents 92-181; spriteComponents 183-219; item schema hook order 221-236. |
| Item components (health etc.) | `scripts/necro/game/data/component/item/HealthItemComponents.lua:9-35`; behavior in `scripts/necro/game/item/HealthItem.lua:132-163`; component registry in `data/component/item/`. |
| Slots | `scripts/necro/game/item/ItemSlot.lua:8-38` — enum. The item-slot load handlers include spell/commonConsumable/bodyArmor/shovel/torch/weapon; a ring can simply set `itemSlot` component. |
| Loot pools / tier weights | `scripts/necro/game/item/ItemGeneration.lua:75-128` (pool weight fields and derivations); tier :216; selection :276-291. |
| Death/drop/cost paths | Starting points: `PriceTag.lua`, `ItemPickup.lua`, `Inventory.lua`, `ItemOverrides.lua`. Search for the component name, do not guess. |

## Real examples to open

- `mods/Sync/item/RegularDrum.lua` — action item with `itemHopInPlace` / sound.
- `mods/Sync/item/WeaponLantern.lua` — weapon, price, texture, hint, weaponPattern.
- `mods/Sync/item/WeaponTrident.lua:232-261` — pool components.
- `mods/CryptArena/CryptArena/game/data/item/Compass.lua` — custom item via template.item().
- `mods/CryptArena/CryptArena/game/data/item/RingPeace.lua:5-8` — modify an existing named item via `event.entitySchemaLoadNamedItem` and a `key`.
- Search `mods` for `itemPool`, `itemHealOnLevelChange`, `itemAttackDamageIncrease` to see usage. Many bundled mods target older Synchrony versions; check for version context.
- `scripts/necro/game/data/item/Ring.lua` — built-in ring definitions (e.g. ring_regeneration at :140-145, ring_wonder at :195-200).
- `scripts/necro/game/data/item/weapon/EnemyWeapons.lua` / `scripts/necro/game/data/spell/DescendSpell.lua` — customEntities.extend used for built-in entity families.

## Programmatic entry points

- `source.py search "PATTERN" --scope scripts|mods|all --path-contains item --limit 30 --context 1`
- `source.py show scripts/necro/game/item/ItemGeneration.lua --start 210 --lines 90`
- `docs.py search "ItemGeneration"`, `docs.py list "components/necro.game.data.component.item" --pages-only`
- `docs.py show "modules/necro.game.data.CustomEntities/" --max-chars 12000`
- `source.py where` — dump, mods, log and game exe paths.

### Useful query seeds

- Component exists? `docs.py search "itemAttackDamageIncrease"` → `source.py search "itemAttackDamageIncrease" --scope scripts --path-contains item --context 2`.
- Event? `docs.py list "events/" --pages-only` then `docs.py show "events/<name>/#event-<eventName>"`.
- Implementation? `source.py search "someComponentName" --scope scripts --path-contains item --limit 20`.
- Where does field get consumed? search an exact assignment `itemHealOnLevelChange =` with spaces; use `--context 2`.
- Could not find in docs? docs entries sometimes have no body; search source. Absence of a search hit is not proof of nonexistence.
- Only search built-in Lua? use `--scope scripts`; include example mods? `--scope all` (default); do not confuse the dump's mods with the installed mods path.

## Debug/test surfaces (short)

- `scripts/necro/debug/DebugCommands.lua:147-165` — `commands.spawn(entityType, dx, dy, attributes)` requires single-player; coordinates relative to local player. Console exposes command names directly (e.g. `spawn("MyMod_Item",1,0)`) because DebugEval maps global lookups to `debugCommands.commands` (`DebugEval.lua:48-59`).
- `DebugCommands.lua:131-145` — `commands.level(n)`: no arg next floor, with arg goToLevel (clamped).
- `DebugKeys.lua` 70-90,172-179 — F1 debug overlay toggle (Shift held or enableDebugKeys); **Shift+F4** opens the Lua console when chat is closed and eval is enabled. F4 alone is ignored by the Shift gate. `DebugEval.lua:33-40,74-117` defines the setting (default OFF, single-player).
- `DebugEval.lua:33-40` — `debugConsole.enabled` default OFF, enum Off/Single-player/On; using it may show a leaderboard warning and disable submissions for the session. Read before enabling.
- `DebugEval.lua:74-156` — debug console flow, entry evaluation and output.
- Game log path from `source.py where`: it is next to `Necrodancer.exe` in `Necrodancer64\NecroDancer.log` (the dump also includes a couple of older logs with a different date, don't mistake them for the live log).

