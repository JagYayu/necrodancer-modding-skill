---
topic: filters
title: Filters
group: technical-concepts
coverage: covered
---

# Filters

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

How handler selection narrows callbacks: entity component filters on entity/object selectors, enum `key` selection on enum selectors, and the negative and list forms that the source accepts. Use this to decide what belongs in a filter and what must stay a runtime check.

## Verified notes

- **Filters are a property of the selector type, not a new event name.** `event.<Name>.add` third argument is the handler; its options table can carry `order`, `sequence` and (for entity selectors) `filter`. The four selector families are OrderedSelector (fixed order keys), EnumSelector (enum matching), EntitySelector (component filter plus order), and ObjectSelector (entity-like plus holder invocations). Evidence: docs: overview/#event-types, #filtering; `scripts/system/events/EntitySelector.lua:10-70`.
- **The documented entity-filter form.** `filter = "chargeRedirectOnHit"` on an entity-selector event runs the handler only for entities whose type has that component; the engine caches the applicable handlers per entity type. Evidence: docs: overview/#filtering. Source `EntitySelector.entityHasComponents` implements the predicate (`EntitySelector.lua:41-55`). The filter is evaluated against `ev.entity`; for a holder event that is the equipped item and `ev.holder` is the object (`docs: overview/#objectholder-events`; `ObjectSelector.lua:1-179`).
- **A list means ALL, not OR.** When the filter value is a table, the source calls `hasAllComponents(entity, filter)`; the entity must have every listed component. A string goes through `typeHasComponent`; a nil filter is true; any other type errors with `Invalid filter type: <type> (expected table, string or nil)`. Evidence: `EntitySelector.lua:41-55`.
- **String negation is a source-only extension.** If a string filter starts with `!`, the source checks `not typeHasComponent(entity, rest)`; there is no leading-negation syntax documented in the overview's filtering section. Treat the negation and the ALL-list form as source-reviewed, not a stable public promise. Evidence: `EntitySelector.lua:41-55`. Do not assume a table containing `!name` is negated: the `!` branch is only in the string arm.
- **The filter checks presence, never values.** `event.objectTakeDamage.add("redirectCharge", {order="redirectCharge", filter="chargeRedirectOnHit"}, ...)` then tests `ev.entity.charge.active` inside the callback. The filter answers only whether the component exists. Evidence: docs: overview/#filtering. A field can change on every turn without a type change, so a value predicate in the options table would be wrong as well as unsupported.
- **Filters are cached per entity type.** The overview states the engine caches applicable handlers by entity type; this is why component membership (static schema data) is usable and a per-turn field value is not. Evidence: docs: overview/#filtering. The cache's invalidation details were not benchmarked here and should be reviewed in the ECS/schema code if you register handlers from unusual places; normal load-time registration is the intended path.
- **Enum selectors use `key`, not `filter`.** Pass `key = SomeEnum.MEMBER`; the handler runs only for that enumerated selector argument. With no `key` the handler runs for every enum value. A key may be a symbolic member or its numeric value in the source indexing path (`EnumSelector.lua:29-60`). EnumSelector's comparison orders by sequence, mod priority and name, not an order key (`EnumSelector.lua:9-17`), so there is no `order` bucket to set and no component filter to apply.
- **Ordered selectors have no component filter.** Their fixed order keys decide order and their handlers do not evaluate `entityHasComponents`; adding `filter` there is not a way to narrow an always-run event. For enum selector callbacks use `key`; for ordered selectors write your own guard at the top of the handler. Evidence: docs: overview/#event-types, #ordering; source selector files in Sources read.
- **Object and holder handlers share one order space.** The object event's handler list is merged with the `holder<Name>` list; a holder handler runs once per matching equipped item with `ev.holder` = object and `ev.entity` = item, and ordering is shared across both lists. Evidence: docs: overview/#objectholder-events; `ObjectSelector.lua:1-179`; `ObjectEvents.lua:1337-1361`. A filter on a holder event therefore tests the item's components, not the holder's.
- **The string second-argument shorthand is an order key, not a filter.** `event.turn.add("handler", "customActions", fn)` means order `customActions` (`docs: overview/#firing-events`). Filters require the options-table form: `event.<Name>.add("name", { order = "...", filter = "..." }, fn)`. Passing a filter as a bare string would be interpreted as an order key or fail the order selector.

## How to do it

1. First write the guard inside the handler (`if ev.entity.charge and ev.entity.charge.active then ... end`) and confirm the event's selector family and documented order keys.
2. If the guard is only `has component`, move it into the options table: add `filter = "componentName"` for an entity-selector event. For a list, include every required component in the table array (all-of).
3. For an enum-selector event, set `key = Enum.Member` instead of writing an equality check; omit it only when every enum value must be handled.
4. Keep runtime checks for field values and for state that may change without a component change. Use an existence check so a typo does not silently return false.
5. On object/holder events, confirm which entity is which: `ev.entity` is the item in holder callbacks, `ev.holder` is the object. Test with at least one equipped item and one empty slot.

## Minimal example

```lua
event.objectTakeDamage.add("redirectCharge", {
    order = "redirectCharge",
    filter = "chargeRedirectOnHit",
}, function(ev)
    if ev.entity.charge.active then
        -- field-value check belongs here, not in the filter
    end
end)
```

Shape from `docs: overview/#filtering`; this is illustrative and was not run. The generated event page's exact order key and fields must be checked in your snapshot.

## Pitfalls and review checks

- `filter` is a component-existence test. It cannot select by health, state, ownership or any field value.
- A table filter is ALL-of. To accept either of two components you need conditional logic in the callback; there is no OR list in the source path read.
- `!component` works only as a string; the docs do not advertise it. Prefer an ordinary check if source-only behaviour matters across versions.
- An invalid filter type raises; a misspelled component string may just never match instead of raising, depending on schema validation. Verify names in generated docs.
- Do not put a filter on an ordered or enum selector and expect it to work: those selectors do not implement component filtering. Use the documented key/order options for that family.
- The filter cache assumes static component membership by entity type. Register handlers at load time; do not assume a runtime-added component invalidates filter caches.
- A filtered-out handler never runs; do not put validation, logging or cleanup that must always happen inside it.

## Open questions

- The docs describe only the plain string filter, while the source adds list/all and `!` negation. No game run was made to confirm the undocumented forms or their stability across versions.
- Cache invalidation and the exact cost of filter dispatch were not measured; the 'cached per entity type' claim rests on the overview and source structure.
- No exhaustive survey of which events use entity/enum/ordered selectors was made here; read each generated event page.

## Sources read

- Manual: overview/#filtering, #event-types, #ordering, #objectholder-events, #event-handler-registration, #firing-events; generated event pages such as events/object/#event-objectTakeDamage.
- Lua: scripts/system/events/EntitySelector.lua:10-70; scripts/system/events/EnumSelector.lua:9-60; scripts/necro/game/object/ObjectSelector.lua:1-179; scripts/necro/game/object/ObjectEvents.lua:1337-1361; scripts/system/events/Events.lua:11-90.
- Cross-check: [Events](events.md), [Components](components.md), [scripting-contract.md](../../scripting-contract.md), [modding-walkthrough.md](../../modding-walkthrough.md).

Related: [Events](events.md) · [Components](components.md) · [Interoperability](interoperability.md) · [Topic index](../../topic-index.md)
