---
topic: entities
title: Entities
group: technical-concepts
coverage: covered
---

# Entities

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Entity wrappers, numeric IDs, queries, lifecycle and safe component access. Use this when holding or passing a game entity between callbacks.

## Verified notes

- **Identity.** An entity has a unique numeric ID; 0 is the null ID and spawned IDs are positive. `entity.id` is the numeric ID and `entity.name` is its type name. Evidence: docs: overview/#entity-wrappers, #entity-wrapper-fields. Source: `ecs.spawn(typeName)` assigns `lastEntityID + 1` and `ecs.resetAll()` resets the counter to 0 (scripts/system/game/Entities.lua:691-709, 739-746). IDs are session state, not stable across a full reset or a save/restore. `object.spawn(objectType, x, y, attributes)` returns an Entity wrapper (generated signature), not just a number.
- **Store the ID, not the wrapper.** Wrappers are silently invalidated by despawning. For state that outlives a callback, store `entity.id` and call `ecs.getEntityByID(id)` again; it returns a wrapper or `nil` when no entity exists. Evidence: docs: overview/#entity-wrappers. Source: `getEntityByID` is `type(entityID) == 'table' and entityID or entities[entityID]` (scripts/system/game/Entities.lua:517-519): passing a table returns it unchanged without checking that it still exists. Use a numeric ID; the table-tolerance is not a validity check.
- **Queries.** `ecs.entitiesWithComponents({ "position" })` returns a generic-for iterator over wrappers in increasing ID order: `for entity in ecs.entitiesWithComponents { "position" } do ... end`. Evidence: docs: overview/#entity-wrappers. Source (scripts/system/game/Entities.lua:625-665): it caches a result array keyed by the component list and appends entities whose type has all of them; do not mutate the returned array. `getEntityTypesWithComponents`, `getEntityPrototype`, `hasAllComponents` and `typeHasComponent` are the lower-level query helpers (586-611, 681-689). `getEntitiesByType(typeName)` returns an array with a deprecated `:next` compatibility method (544-556).
- **Component access and defaults.** Fields are strongly typed and strictly follow the component schema. A valid component the entity lacks reads as `false`; a missing field raises an error; writing a constant field raises an error. Evidence: docs: overview/#components, #nil-safety, #mutable-and-constant-fields. Source default errors: `Attempt to read non-existent field <component>.<field>. <didYouMean>` and `Attempt to write to constant field ...` / `... non-existent field ...` (Entities.lua:63-79). Field initial values come from the entity type, then the component field default, then the per-type fallback 0/false/""/{} (docs: overview/#entity-types).
- **Invalid component names raise only in dev mode.** The docs say an invalid component name raises. In this snapshot the entity proxy raises `Attempt to access invalid component ...` only when `verboseWarnings` is true; the ECS schema-reload handler sets that flag to `modLoader.isAnyUnpackagedModLoaded()` (Entities.lua:207-234, 985-1017; it starts false at 36). In a packaged mod a typo therefore returns `false` like an absent valid component. Guard existence checks and verify field names from generated docs; do not rely on the exception. Source also provides the undocumented negation accessor `entity["!sprite"]` (207-234).
- **Writes.** Writing a field (`entity.health.health = ...`) updates the field. Assigning a table to a whole component merges into the current component table rather than replacing it; assigning a non-table raises `Attempt to write directly to component <component>` (Entities.lua:207-234). To keep a value you must read and write the individual field; omitted keys of an assigned table keep their old value.
- **Spawn and despawn.** `ecs.spawn(typeName)` creates a wrapper from the type's initial field values; an unknown type raises `Unknown type: <name>` (Entities.lua:691-709). `ecs.despawn(entityID)` clears an existing entity; despawning a missing ID logs a warning instead of erroring (730-737). Use the wrapper returned from `object.spawn` at the point of creation, and re-query after removal; docs and source reviewed here confirm only the ECS-level `ecs.despawn(entityID)` removal path (an `Object.despawn` API was not found in the offline docs lookup).
- **Conversion (type change).** The low-level `ecs.convert(entity, targetTypeName)` exists and does cache invalidation in place (Entities.lua:758-803), but docs: overview/#conversions says explicitly not to use it: use `object.convert(entity, targetType)` from `necro.game.object.Object`, which enqueues the conversion so running handlers do not see removed components. Conversion keeps the ID and reinitialises the wrapper in place; target components are added with defaults and shared fields preserved.
- **Event references are short-lived too.** Entity wrappers in `ev.entity` remain valid only for the firing; do not retain them after the callback. See [Filters](filters.md) for the component checks that guarantee a component exists in a handler.

## How to do it

1. Save just the numeric ID (`entity.id`) if state outlives the current callback. Re-fetch at the start of the next callback and nil-check the result.
2. Then nil-check the component: `if entity and entity.health then ... end`. Use a component filter for hot handler paths instead of a string of checks.
3. Iterate with `for entity in ecs.entitiesWithComponents { ... } do ... end` for small queries in a safe in-turn context; do not copy or sort the cached array.
4. Change the type with `object.convert`; re-read fields after conversion because target components may be newly defaulted.
5. Never write a constant field or a field not listed in the generated component page.

## Minimal example

```lua
local ecs = require "system.game.Entities"

event.turn.add("entityWrappersExample", { order = "customActions" }, function(ev)
    for entity in ecs.entitiesWithComponents { "position" } do
        -- Safe: this iterator guarantees the position component.
        print(entity.id, entity.name, entity.position.x, entity.position.y)
    end
end)
```

Adapted from the official overview example (docs: overview/#entity-wrappers). It is source/doc-shaped only and was not run.

## Pitfalls and review checks

- A held wrapper after despawn or after a snapshot restore is stale; always re-fetch by numeric ID.
- A valid absent component is `false`, not `nil`. An invalid component can also be `false` for a packaged mod, so verify spelling against the docs first.
- `getEntityByID` returning a table argument unchanged is a source detail, not an existence check. Do not pass wrappers as IDs.
- Constant fields reject writes at runtime; read the component page for the field's mutability.
- Whole-table component assignment merges (source detail); it does not reset unspecified fields. Prefer field writes.
- `ecs.convert` is not the supported conversion entry point; use `object.convert`, which enqueues the change.
- IDs can change in meaning after a full reset/save load; do not persist bare entity IDs across runs or save files.

## Open questions

- The docs say an invalid component name raises, while the source gates that check on `modLoader.isAnyUnpackagedModLoaded()`. No game run was done to compare packaged and unpackaged output.
- The wrapper fields and the `entity["!component"]` negation accessor are source-reviewed here but not described in the overview.
- No entity-lifecycle, serialization or conversion experiment was run for this topic.

## Sources read

- Manual: overview/#entity-component-system, #entity-wrappers, #components, #mutable-and-constant-fields, #entity-types, #nil-safety, #conversions, #entity-wrapper-fields; Object.spawn signature docs.
- Lua: scripts/system/game/Entities.lua:36, 63-79, 207-234, 517-519, 544-556, 586-611, 625-665, 681-709, 730-746, 758-803, 985-1017.
- Cross-check: [modding-walkthrough.md](../../modding-walkthrough.md) §2; [Components](components.md).

Related: [Components](components.md) · [Events](events.md) · [Synchronization](synchronization.md) · [Topic index](../../topic-index.md)
