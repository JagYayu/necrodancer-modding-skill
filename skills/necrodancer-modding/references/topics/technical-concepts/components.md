---
topic: components
title: Components
group: technical-concepts
coverage: covered
---

# Components

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Entity component schemas: the strongly typed field model, field descriptor helpers, default values, `components.register`, component dependencies and the schema events that consume them. Use this before reading a component field, registering a new component, or adding a data-only component to an entity type.

## Verified notes

- **The contract is a named, strongly typed schema.** An entity wrapper exposes `entity.componentName.fieldName` for reading and writing; a component obtained from a guaranteed source (an `ecs.entitiesWithComponents` iterator or a filtered object handler) has the field type declared in the entity schema. Fields are either mutable or constant. Evidence: docs: overview/#components, #mutable-and-constant-fields.
- **Constants vs mutable fields.** A constant is defined once per entity type and cannot be changed on an instance; writing one raises an error. Mutable fields are per-instance runtime state. Constant fields are not serialized in snapshots, which matters for large strings/tables copied every turn. Evidence: docs: overview/#mutable-and-constant-fields. Source: `fieldDefinition` stores `mutability = "constant"` for `constantDefinition`, otherwise nil (`scripts/necro/game/data/Components.lua:138-155`).
- **The field-helper vocabulary.** `components.field.{string,bool,int,float,entityID,table,enum}` are listed in the generated module page, with `components.constant.string/bool/int/float/table/enum` plus `components.constant.localizedString(name, default, alias)` for immutable fields (there is no `constant.entityID` helper in this snapshot). Each helper returns a descriptor table with `name`, `type`, `default`, `mutability` and, for enums, `enum`; `localizedString` adds `localize`. Evidence: docs: modules/necro.game.data.Components/; source: `scripts/necro/game/data/Components.lua:138-233`.
- **Defaults come from the descriptor.** When `default` is nil the helper falls back to `false` (bool), `0` (int/float/entityID), `""` (string) or `{}` (table). Non-nil defaults pass a validator: integers must be whole numbers in the range computed by `intValidator(54, true)` (approximately +/-2^53), `entityID` defaults must be exactly 0, table defaults must be tables of boolean/nil/number/string keys and values with a nesting limit of 50. Evidence: `Components.lua:21-136, 138-151`. These are checks on the declared default, not a claim that every later field write is range-checked.
- **`int8`/`int16`/`int32`/`int64` are aliases, not sized types.** Both `components.field` and `components.constant` assign those names to the same `int` helper; the only integer validator is `intValidator(54, true)`. Do not rely on an `int8` field wrapping or rejecting outside 8-bit range. Evidence: `Components.lua:116-119, 161-168, 198-205`.
- **`components.register` takes an array per component.** It accepts a table keyed by component name whose value is a list of field descriptors, iterated with `ipairs`; descriptors where `entry.isDependency` is true are collected as dependencies, everything else becomes a field. A map of field-name to descriptor is the wrong shape: `ipairs` sees nothing and the component is registered with no fields. Evidence: `Components.lua:242-279`; docs: `Components.register(components)` says it maps a name to its list of fields.
- **Registration is namespaced and load-time.** `register` calls `scriptMetaInfo.validateAndPrefix(componentName)`; the component name gets the mod namespace, field names do not. Names must be non-empty ASCII letters/digits/underscores; a prefix belonging to another namespace is rejected (`Invalid identifier ...`). Evidence: `Components.lua:242-245`; `scripts/system/mod/ScriptMetaInfo.lua:53-89`. `scriptMetaInfo` is an internal module - do not require it from mod code (docs: modules/system.mod.ScriptMetaInfo/); call `components.register` and let the loader prefix the name. Registration installs an `event.componentSchema` handler named after the component (`addComponents` order bucket), so register from load-time code, not from a gameplay callback. Evidence: `Components.lua:255-277`; docs: overview/#event-handler-registration (runtime registration is forbidden).
- **Use the final name at every access site.** Field error from the Aftertone acceptance: `Aftertone/Aftertone.lua:152: Attempt to access invalid component aftertoneEchoRing on Aftertone_EchoRing. Did you mean itemCommon?` A `components.register` key `aftertoneEchoRing` in namespace `Aftertone` becomes `Aftertone_aftertoneEchoRing`. Registrations/pass names use the same `validateAndPrefix` as entities; field names (`echo`, `count`) are not prefixed. Therefore every entity-definition key, `filter = ...` string, and runtime read (`ev.item[FINAL]`) must use the final form. Field-confirmed fix: keep `local RING_COMPONENT = "Aftertone_echoRingState"` and use that one constant in all three places, including `components.register({[RING_COMPONENT] = ...})`. See the complete skeleton in [preflight.md](../../preflight.md) `4; `scripts/preflight_mod.py` lists final names and warns about bare references.
- **Schema events build defaults.** The `event.entitySchemaGenerate` handler (`components` order bucket) clears the dependency/localization maps, fires the `componentSchemaSelector`, then copies every `field.default` into `componentDefaults[component.name][field.name]` (and copies the table). `components.getComponentDefaults()` returns that map; `components.getLocalizableFields(name)` returns captured localization entries. Evidence: `Components.lua:295-301, 354-374`.
- **Dependencies can add/remove companion components.** Include `components.dependency(target)` in a component's descriptor list, or call `components.registerDependency(source, target)`. Dependencies cause `entity[dependee] = {}` to be added recursively during `event.entitySchemaLoadEntity` when the source is present, and cause dependers to be set false when the depended-on component is false. Evidence: `Components.lua:281-293, 303-353`. `registerDependency` installs a `componentSchema` handler named `source .. '_' .. target` in the `addDependencies` bucket (`288-292`).
- **Existing component data is plain Lua tables.** Source-reviewed item-era examples: `itemAttackDamageIncrease` (`{increase=1}`), `itemHealOnLevelChange` (`{health=...}`), `itemPrice` and `itemPoolChest` (`{weights={...}}`). Evidence: `scripts/necro/game/data/component/item/HealthItemComponents.lua:9-35`; `scripts/necro/game/item/ItemGeneration.lua:75-128`. Item/schema-shaping hooks such as `event.entitySchemaLoadNamedItem` and `entitySchemaLoadItem` fire during schema definition, not runtime mutation: `scripts/necro/game/data/item/CommonItem.lua:74-88, 221-236`.
- **Reading rules live in Entities.** A valid absent component reads as false, missing fields and constant writes can raise, and invalid component names are only loudly diagnosed in some loader modes. See [Entities](entities.md) for wrapper lifetime, nil-safety and the source-verified `verboseWarnings` caveat. This page does not repeat those claims. Evidence: docs: overview/#nil-safety; `scripts/system/game/Entities.lua:63-79, 207-234`.

## How to do it

1. Before inventing a component, search the generated components pages (`docs.py search <name>` and `docs.py toc components/` or the module page) and the dump. Confirm the field's type, default and whether it is constant.
2. Read fields through an entity wrapper; use an event filter or an `ecs.entitiesWithComponents` query to guarantee presence, then check the value inside the callback. A component filter is presence only, never a value test.
3. If none fits, register a new component at module top level with an array of field descriptors and a unique unprefixed name. Let `components.register` add the namespace.
4. Put `components.constant.*` on values fixed for the entity type (cost, ids, static metadata); use mutable `components.field.*` only for changing per-instance state.
5. If another component implies yours, use `components.dependency(target)` inside the list or `registerDependency`; never attach components to an existing live entity at runtime.

## Minimal example

```lua
local components = require "necro.game.data.Components"
local customEntities = require "necro.game.data.CustomEntities"

-- Namespace MyMod: the final name must be namespace-prefixed.
local SPARKLE = "MyMod_sparkleCounter"
components.register {
    [SPARKLE] = {
        components.field.int("count", 0),
        components.constant.bool("enabled", true),
    },
}

customEntities.extend({
    template = customEntities.template.item(),
    name = "Sparkle Wand",                 -- final entity id: MyMod_SparkleWand
    components = { [SPARKLE] = { count = 0 } },
})

event.inventoryEquipItem.add("myModResetSparkle", { filter = SPARKLE }, function(ev)
    local sparkle = ev.item[SPARKLE] -- final component name, NOT "sparkleCounter"
    if sparkle then
        sparkle.count = 0
    end
end)
```

If you register the bare key `sparkleCounter = {...}` instead, `components.register` internally stores `MyMod_sparkleCounter`; your later `filter` and socket must spell the final name (or build it once: `local SPARKLE = "MyMod_" .. "sparkleCounter"`). Field names stay `count` and `enabled`. The shape follows `Components.lua:242-279` and the Aftertone working skeleton; entity/event validity was field-reported only for Aftertone's `inventoryEquipItem` handler. Not run here.
## Pitfalls and review checks

- A map `{ foo = components.field.bool("foo") }` instead of a list makes an empty component, because `register` uses `ipairs`. Check the count of descriptors.
- `int8..int64` aliases all use the same 54-bit signed integer validator. Do not depend on tighter widths, truncation or unsigned behaviour.
- Table defaults are validated at declaration; use only simple keys/values and respect the depth limit. A cycle in a default raises at registration.
- `components.register` is namespace-aware and load-time; do not hard-code another mod's prefix or call `scriptMetaInfo` helpers directly - that module is internal to the game.
- **A short component name in a filter/read is a runtime error.** Registering `fooBar` in namespace `MyMod` gives `MyMod_fooBar`; `entity.fooBar` or `filter = "fooBar"` can fail when the entity is used (`Attempt to access invalid component ... Did you mean itemCommon?`). Use the final name consistently; see [preflight.md](../../preflight.md) `4 and run `scripts/preflight_mod.py`.
- A constant write raises; mark a field mutable before you plan to change it per instance. Do not add fields to an existing built-in component at runtime.
- A component that is absent is false for a valid name, while a misspelled name may also read as false in packaged mods. Verify names in generated docs; see [Entities](entities.md).
- Dependencies are recursive and remove dependers when the prerequisite component is false; do not use a dependency to model temporary runtime state.

## Open questions

- The complete built-in component inventory (per namespace and per entity type) was not catalogued here. Use the generated components pages and signatures.
- Whether components registered by mods are visible to all entity schema builds and how reload ordering behaves with several mods was read in source but not exercised in a game run.
- Runtime validation strength for values written after schema load (beyond default validators) was not tested here.

- Field-confirmed for this snapshot: Aftertone's custom ring component was read via the final name after user fix; the validator/checker is static and cannot prove every dynamic access path.

## Official-mod examples (v0.14.0 — static source review only)

- **Register custom components** with `Components.register` — Drift defines six for its car physics/skin state. HyperRando uses `components.registerDependency` to add companions missing from randomized prototypes. [Drift study](../../official-mod-studies/drift.md) · [HyperRando study](../../official-mod-studies/hyperrando.md)
- **String tag pattern (RC).** Register `RC_ref = {field.string('id')}` and, in `entitySchemaLoadEntity` order `mystery`, default it to `ev.entity.name`; lookup is a linear scan of `ecs.entitiesWithComponents{'RC_ref'}`. [RC study](../../official-mod-studies/rc.md)
- **Advanced, version-sensitive:** RC's `componentSchema` override wraps the base builder then sets a field's mutability to 0 so scripts can write `tween.duration`. Source observation, not a recommended extension point. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: overview/#components, #mutable-and-constant-fields, #entity-types, #entity-component-system, #nil-safety; modules/necro.game.data.Components/ (functions and field helper headings).
- Lua: scripts/necro/game/data/Components.lua:21-151, 157-233, 242-301, 303-374; scripts/system/mod/ScriptMetaInfo.lua:53-89; scripts/necro/game/data/component/item/HealthItemComponents.lua:9-35; scripts/necro/game/data/item/CommonItem.lua:74-88, 221-236; scripts/necro/game/item/ItemGeneration.lua:75-128.
- Cross-check: [modding-walkthrough.md](../../modding-walkthrough.md) component registration example; [Entities](entities.md); [Events](events.md).

Related: [Entities](entities.md) · [Events](events.md) · [new-item.md](../../new-item.md) · [Topic index](../../topic-index.md)
