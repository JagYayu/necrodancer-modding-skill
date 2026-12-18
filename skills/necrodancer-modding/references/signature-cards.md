# Lua signature cards — sampled from the dump

These are auto-extracted **locators**, not a type system or full API reference. The full generated index has **10,521** cards (4,810 `function`, 3,805 `local`, 1,906 `field` definitions) in `../data/source_signatures.jsonl.gz`. Regenerate it from a dump with `python scripts/build_signatures.py` (or pass `--dump <dir>`). Each card records the **defining line** in `scripts/` or `mods/`.

Query it:

```text
python scripts/source.py sig "customEntities" --limit 40
python scripts/source.py sig "itemGeneration" --path-contains game/item
python scripts/source.py sig "extend" --path-contains CustomEntities.lua
```

`sig` is a regex over name, signature text and path. Then read the cited file to confirm the contract and the shape of each argument table: `source.py show <path> --start <line> --lines 30`. Local function cards can still be useful context, but are not public extension points.

## High-value cards for the item workflow

| Card (verbatim) | Source line | Use |
|---|---|---|
| `function customEntities.extend(parameters)` | scripts/necro/game/data/CustomEntities.lua:48 | the primary new-entity entry point |
| `function customEntities.template.item(xmlName)` | scripts/necro/game/data/CustomEntities.lua:30 | new-item template; `xmlName` may be omitted |
| `function customEntities.register(definition, extras)` | scripts/necro/game/data/CustomEntities.lua:112 | lower-level registration |
| `function commonItem.registerNamedItem(name, data)` | scripts/necro/game/data/item/CommonItem.lua:74 | older item data-table registration style |
| `function commonItem.basicComponents(entity, data)` | scripts/necro/game/data/item/CommonItem.lua:92 | what the common item data fields build |
| `function commonItem.spriteComponents(entity, data)` | scripts/necro/game/data/item/CommonItem.lua:183 | sprite name -> texture mapping |
| `function components.register(components)` | scripts/necro/game/data/Components.lua:242 | register a reusable component definition |
| `function scriptMetaInfo.validateAndPrefix(name)` | scripts/system/mod/ScriptMetaInfo.lua:69 | custom name/namespace validation |
| `function itemGeneration.choice(args)` | scripts/necro/game/item/ItemGeneration.lua:203 | data-generation entry (check the pipeline before calling) |
| `function health.heal(parameters)` | scripts/necro/game/character/Health.lua:84 | runtime healing API |
| `function inventory.add(item, holder)` | scripts/necro/game/item/Inventory.lua:254 | give an entity/inventory an item at runtime |
| `function currency.add(entity, currencyType, amount, item)` | scripts/necro/game/item/Currency.lua:132 | currency manipulation; check argument enum |

**Item helper annotations:** the 22 creation/query/transmutation/destruction functions from Marukyu’s developer guide are summarized with their exact arguments, returns, and caveats in [item-lifecycle.md](item-lifecycle.md) §5.

### The call-shape warning that cost the first acceptance run

`customEntities.extend(parameters)` takes **one table argument** — the `()` is not a list of three arguments. This valid call is:

```lua
customEntities.extend({
	template = customEntities.template.item(),
	name = "MyItem",
	components = { ... },
})
```

Its Lua parameter table is read at `scripts/necro/game/data/CustomEntities.lua:48-58` (fields `template`, `name`, `components`, `data`, `preserveMappingComponents`, `modifier`; see also the docs page `modules/necro.game.data.CustomEntities/`). The docs page has an `extend` heading but **no body text** in the generated manual. When a docs anchor has no body, do not guess parameter names: read the definition line and the following lines.

Before writing a call: run `source.py sig <functionName>`, compare the arity, and read the cited implementation lines if the table fields are non-obvious. Prefer the docs page for field types/descriptions, then source for actual behavior.

## Other commonly useful definitions (confirm context before use)

- Event registrations are not enumerated by this function scanner. The canonical syntax is in the official overview at `overview/#event-handler-registration` and is shown in scripting-contract.md: `event.<Name>.add("<Handler>", {order=..., sequence=..., filter=...}, function(ev) ... end)`.
- Use `docs.py search "<name>" --limit 8` to obtain anchored docs locations (e.g. `modules/necro.game.item.ItemGeneration/`); then `docs.py show "<page>/"` for clean full-page text or `docs.py show "<anchor>"` for the snippet.
- `source.py search` still searches the raw dump when you need callers, guards, defaults, or data-table usage: e.g. `source.py search "itemHealOnLevelChange" --scope scripts --context 1`.
