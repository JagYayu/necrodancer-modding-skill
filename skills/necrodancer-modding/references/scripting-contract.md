# Scripting contract — Synchrony v4.2.1-b5713

This is the concise survival guide. Always verify exact signatures and fields with the manual or dump.

**Before writing any call:** look up `source.py sig <name>` and compare arity. `customEntities.extend(parameters)` takes exactly one table — see signature-cards.md and CustomEntities.lua:48-58.

## Load time vs run time

From the official overview (docs: `overview/#load-time-vs-run-time`):

- **Load time** is when Lua modules and mods are being loaded. You may initialize module locals, call `require`, read static module members, and **register event handlers**.
- At load time you **must not access or modify ECS/entities, entity schemas, or call gameplay functions that fire events**. Those are **run time** operations and belong inside an event handler.
- A top-level `require` loads the module eagerly. If that module has load-time side effects or references runtime state, delay it: `require` it inside the callback. (Keep a local cache if needed.) A member access at top level creates a load-time dependency too.
- If a function only constructs data tables and does not touch live entities/schemas, it can be called at top level. When uncertain, move it into a handler.

Typical top-level load allowed (schema registration):
```lua
local customEntities = require "necro.game.data.CustomEntities"
customEntities.extend({ template = customEntities.template.item(), name = "MyItem", components = { ... } })
```

Typical runtime (inside a handler):
```lua
event.turn.add("printSomething", { order = "playerActions", sequence = -1 }, function(ev)
	print("Current turn ID:", ev.turnID)
end)
```
(the example above is copied from docs: overview/#event-handler-registration).

## Event handlers

Docs: `overview/#event-handler-registration` (the generatable anchor is `#event-handler-registration`).

```lua
event.<EventName>.add("<HandlerName>", { order = "<OrderKey>", sequence = <number> }, function(ev)
	-- use ev fields; mutate components here if the event allows it
end)
```

- `<HandlerName>` is an alphanumeric debug/override identifier. It is automatically prefixed with your mod namespace (`ModName_HandlerName`) and must be unique per event. `nil` is accepted (useful in loops) but discouraged for ordinary handlers.
- `order` and `sequence` choose execution order relative to other handlers of that event. Only use an order name that the event documentation lists. Omitting the options table is common for plain registration.
- The callback receives one table, `ev`. Its fields and when it fires are documented on that event's page and implemented in its source. `print(ev)` from a temporary handler is a way to inspect the table (it can be huge).
- Handler bodies may call gameplay functions and mutate live state, subject to the event's semantics (server/client authority, validation, event cancellation, etc.). When in doubt, read the firing site.

### Filters

Docs: `overview/#filtering`. A filter restricts invocation to entities that have a component:

```lua
event.objectTakeDamage.add("redirectCharge", {
	order = "redirectCharge",
	filter = "chargeRedirectOnHit",
}, function(ev)
	if ev.entity.charge.active then
		-- ...
	end
end)
```

Unlike an unconditional handler that checks a field yourself, `filter = "componentName"` lets the engine cache applicable handlers per entity type. The example is from the overview; the specific fields may differ by event.

Some events use a **key selector** (enum selector) rather than a component filter: the handler option is commonly `{ key = "someName" }`. A real example: `event.entitySchemaLoadNamedItem.add("modifyRingOfPeace", { key = "ring_peace" }, function(ev) ... end)`. The valid keys and applicable filter mode are on the event's docs page; do not mix them up.

## ECS and components

- Entities are Lua tables; component fields are read and written directly: `entity.health.health`, `entity.position.x`, etc. Use `if entity.someComponent then ... end` when a component is optional.
- **Component sets are static per entity type.** From the overview: you cannot add or remove components at run time. Define the entity's components in the schema at load time (CustomEntities, Components.register, etc.); change only field values later.
- Discover names and component fields from docs pages (e.g. `components/necro.game.data.component.item.*`) and from `scripts/necro/game/data/component/**`. Confirm write semantics in the behavior code.

## Names, metadata, and mod loading

- `mods/<namespace>/mod.json` is the mod metadata. Fields include `namespace`, `name`, `version`, `api.scriptPath` (and possibly `dependencies`, `synchronyVersion`, `tags`, `description`, `author` in this snapshot).
- The mod directory name and namespace must match (for mod scripts/paths). Existing examples: dump/mods/Sync, dump/mods/Amplified.
- The in-game New Mod template sets `api.scriptPath = ""`: **the mod root** is the script root. A non-empty scriptPath (for example "scripts") points at that subfolder. Default config loader uses "scripts" when the field is absent; the template explicitly sets it to empty. See `scripts/necro/mod/ModTemplate.lua:46-48,113-121` and `scripts/system/mod/ModScriptProvider.lua:168-190`.
- Script files under that path are auto-loaded recursively (`ModScriptProvider.lua:75-93,130-148`; `ScriptLoader.loadAll` 472-489). Do not rely on a file name doing nothing; all loaded .lua files execute top-level code.
- `ScriptMetaInfo.validateAndPrefix` (`scripts/system/mod/ScriptMetaInfo.lua:69-89`): names are alphanumeric+underscore. A name with no underscore is auto-prefixed with `<Namespace>_`; a name with an underscore must already begin with `<Namespace>_` or it raises `Invalid identifier ... (mod namespace is ...)`. Prefer a bare camelCase name for new custom entities.
- **Components follow the same namespace rule (field-confirmed).** `components.register` calls `validateAndPrefix` (`scripts/necro/game/data/Components.lua:242-279`). In namespace `Aftertone`, a registered key `aftertoneEchoRing` becomes `Aftertone_aftertoneEchoRing`; use that **final** name in entity definitions, `filter` strings and runtime reads (`ev.item[FINAL]`). A bare name failed with: `Attempt to access invalid component aftertoneEchoRing on Aftertone_EchoRing. Did you mean itemCommon?` Field names stay unprefixed. [preflight.md](preflight.md) §4 + `scripts/preflight_mod.py` print final names and warn about bare references.

- Event handler names get the namespace prefix automatically. Do not add it yourself unless you know the override semantics.

## Data-driven schema entry points

- New custom entity: `require "necro.game.data.CustomEntities"`; `customEntities.extend { template = customEntities.template.item(), name = "...", components = { ... } }`. `extend` validates the name, merges template -> data -> components, supports a `modifier` callback, then registers via the `entitySchemaGenerate` event. Source: `scripts/necro/game/data/CustomEntities.lua:48-110`. The item template helper is at :30-37.
- Modifying an existing named entity: `event.entitySchemaLoadNamedItem` with a `key` equal to its XML name. Real usage: bundled CryptArena RingPeace (search `modifyRingOfPeace`).
- Item loader pipeline: `EntityGenerator.lua:27-43` calls `common` → `itemPools` → `graphics` → weapon/... → `overrides` → `slotOverrides` → `namedOverrides` → ... Its input after XML is `params.data` plus filled components. `customEntities.extend` modifies the resulting definition (not the raw ev.data.slot).
- If an existing component already encodes the behavior, use it. For custom runtime behavior, register an event handler and keep it narrowly filtered.

## Practical rules

1. Use exact case and spelling from docs or Lua. Lua is case-sensitive; most component names are camelCase; slot values and event keys differ.
2. For any uncertain call, inspect both contract and the line where it is consumed; never infer from a similar-sounding name.
3. A handler name must be unique per event per namespace; choose descriptive names like `healOnLevel` not generic "handler".
4. Avoid per-frame/global handlers if an event exists; filtering is cached and cheaper.
5. Log errors using `print` only for diagnostics; remove noisy prints later. The game log is read from the path in `source.py where`.
6. When you copy code from a bundled mod, adapt its namespace and check for API version differences; bundled mods span older Synchrony releases.

