---
topic: events
title: Events
group: technical-concepts
coverage: covered
---

# Events

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The event selector system at load and run time: `event.<Name>.add`, selector families, handler order, filter options, object/holder events, firing, overrides and registration diagnostics. Use this for every mod hook and for coexisting with other mods. Field-level filtering is covered in [Filters](filters.md).

## Verified notes

- **Registration has two call shapes.** `event.turn.add("printSomething", { order = "playerActions", sequence = -1 }, fn)` is the options-table form; the docs also show `event.turn.add("example", "customActions", fn)` where a string in the second position is the order key. A handler receives one `ev` table. Evidence: docs: overview/#event-handler-registration, #firing-events; `scripts/core/EventRegistry.lua:145-168` takes `(name, key, func)` and passes the key through. Use the options table whenever a filter or sequence is needed; the string form cannot carry them.
- **Handler names are namespaced and unique per event.** The loader prefixes the name with `<ModNamespace>_<HandlerName>`; two handlers with the same name on one event fail with `Multiple functions with the name '<name>' registered for event '<eventType.name>'` (source, `scripts/system/events/Events.lua:35-90`). The docs say the name is auto-prefixed; a name that is already correctly prefixed is not prefixed again (`ScriptMetaInfo.validateAndPrefix`, `scripts/system/mod/ScriptMetaInfo.lua:53-89`).
- **Docs/source conflict: `nil` handler names.** The docs say nil is allowed for generated loop handlers, but `EventRegistry.add` stores the handler in `tbl[name]` via `appendAt` with no nil special case (`scripts/core/EventRegistry.lua:123-168`); indexing a Lua table with nil fails. Always pass a non-empty string until this is tested. Prefer unique names; a generated nil name is not a safe pattern in this snapshot.
- **Register only at load time.** `add` at runtime errors with `Attempt to register handler '<name>' for event '<event>' at run time.` (EventRegistry.lua:145-168); the same guard exists for `override` and `registerSelector` (169-198, 263-279). Load-time restrictions: `getSelector` and `fire` before load-time registration has finished error (`Attempt to get selector for event '<name>' at load time.`, `Attempt to fire event '<name>' at load time.`, lines 202-215). Register top-level, then let the engine fire.
- **A misspelled event name need not error at registration.** The `event` proxy auto-creates an empty event type for an unknown key (`EventRegistry.lua:219-242`); it stays without a selector. `event.getEventTypesMissingSelectors()` (248-261) and `getInvalidHandlers` report these. The invalid-handler collector only includes handlers from mods not loaded as a package (`not modLoader.isLoadedAsPackage(extractModName(handler.script))`, Events.lua:130-168), so do not rely on the validator surfacing every mistyped hook. Check event spelling against the generated event pages.
- **Four selector families decide what the options mean.** Ordered selectors use a fixed list of order keys; enum selectors match a handler key against an enum value; entity selectors filter by components on `ev.entity` and accept order/sequence/filter keys; object selectors mirror entity selectors for an object and add a `holder<Name>` variant that tests the equipment holder. Evidence: docs: overview/#event-types, #objectholder-events; `scripts/system/events/EntitySelector.lua:10-21, 41-70`; `scripts/system/events/EnumSelector.lua:9-17`; `scripts/necro/game/object/ObjectSelector.lua:1-179`.
- **Order bucket comes before sequence.** The official ordering text says the order key is compared first; within the same bucket sequence goes ascending (built-ins are 0; a float is allowed), then modded handlers before built-ins at equal sequence, then mod load order, then lexicographic handler name (`docs: overview/#ordering`). Source comparison in `EntitySelector.compareEntries` is index ascending, sequence ascending, modPriority descending, name ascending, then the fallback comparison (`EntitySelector.lua:10-21`); overrides are sorted by sequence ascending, mod priority descending, script name and index (`Events.lua:11-21`). A very negative sequence cannot jump into an earlier order bucket. Do not use ordering as an API contract beyond choosing the documented bucket and a small offset.
- **Enum selectors have no order bucket.** `EnumSelector.compareEntries` compares sequence, mod priority and name only (`EnumSelector.lua:9-17`). `opts.key` selects one enumerator value; omitting the key makes the handler run for every enum value (`#filtering`). A `key` may be a symbolic enum member or its numeric value; the source indexes the enum table (`EnumSelector.lua:29-60`).
- **Entity filters are component-presence filters, not value checks.** `filter="chargeRedirectOnHit"` runs only for entities with that component; a list requires ALL components; a leading `!` on a string negates the type check. The engine caches matching handlers per entity type. Evidence: docs: overview/#filtering; `EntitySelector.lua:41-55` (`hasAllComponents` for lists, `typeHasComponent` for strings and `not typeHasComponent(rest)` for `!`). An invalid filter type errors with `Invalid filter type: <type> (expected table, string or nil)`. See [Filters](filters.md).
- **Object events invoke holder handlers too.** For each `objectXYZ` firing, handler lists for the object event and its `holderXYZ` counterpart are merged; the holder handler receives the equipped item as `ev.entity` and the holder as `ev.holder`, and runs once for each matching equipped item. `objectEvents.fire(name, entity, params)` sets `ev.entity` to the object before firing and restores the previous entity/`holder` afterwards; an unknown object event name errors with `Invalid object event type %s. %s` (`ObjectEvents.lua:1337-1361`). Evidence: docs: overview/#objectholder-events; `ObjectSelector.lua:1-179`; `ObjectEvents.lua:1337-1361`.
- **Firing and selector access.** The docs show `event.clientPlayerList.fire({...}, netplay.PlayerAttribute.NAME)` and `objectEvents.fire("respawn", entity, {...})`; non-object selectors take an event table plus the selector argument (an entity type for entity selectors or an enum value for enum selectors). The event's selector may also be fetched with `event.<Name>.getSelector()`; source `EventRegistry.getSelector` is what `fire` uses (`EventRegistry.lua:200-215`). Event tables are short-lived per firing; do not retain `ev` or `ev.entity` after the callback.
- **Overrides wrap an existing named handler.** `event.spellcast.override("grantRandomItem", {sequence=1}, function(func, ev) ... end)` is the documented last-resort form; call `func(ev)` to run the original or omit it to suppress it. The override name must match the original handler name, the sequence must be a number (`Invalid override sequence number (expected number, got <type>)`, `EventRegistry.lua:169-198`), and an override that finds no existing entry is silently skipped (`Events.lua:56-84`).
- **Override call order disagrees between docs and source.** The docs overview says higher-sequence handlers execute last. In `Events.lua`'s wrapping loop the sorted overrides are applied from low to high: each new function captures the previous `entry.func`, so the highest-sequence override is the outermost wrapper and is entered first. Its call to `func(ev)` reaches lower sequences. No game run has confirmed which wording users should rely on; avoid depending on override-vs-override order (see Open questions).
- **Script unload cleans up.** `EventRegistry.removeScriptHandlers` removes the script's handlers and selectors (`EventRegistry.lua:65-83`); a reload must not rely on stale handler state after that cleanup.

## How to do it

1. Open the generated event page and check its selector family, order column and parameter table. Do not guess event or order-key names.
2. Add a uniquely named handler at top level. With options: `event.<Name>.add("myHandler", { order = "<documentedKey>", sequence = 0, filter = "<component>" }, fn)`; omit order/sequence when no special order is required.
3. For object events use the object page; the holder counterpart is separate. Reach item state through `ev.entity` only when the filter guarantees it, and keep all other checks inside the callback.
4. Prefer adding handlers over overriding built-ins. If an override is unavoidable, pin the target name and version, call `func(ev)` unless suppression is deliberate, and verify the generated handler list in the target snapshot.
5. To fire: use the documented `fire` call for that event's selector; call it only after load-time registration. Never use a gameplay event to mutate state during load.

## Minimal example

```lua
event.turn.add("printSomething", { order = "playerActions", sequence = -1 }, function(ev)
    print("Current turn ID:", ev.turnID)
end)
```

From the documented registration example (`docs: overview/#event-handler-registration`). It is illustrative and was not run. The string shorthand `event.turn.add("printSomething", "playerActions", fn)` appears in docs #firing-events; use the options table when you need a filter or sequence.

## Pitfalls and review checks

- A misspelled event name can register an orphan event with no selector; check `event.getEventTypesMissingSelectors()` and use the generated pages. Do not rely on invalid-handler checks for packaged mods.
- Do not pass nil as a handler name. The docs allow it for generated loop handlers, but this snapshot's `appendAt` has no nil branch.
- A negative sequence cannot cross an order bucket. Within a bucket, ordering depends on sequence, mod priority, name and fallback; never use it as your only coordination contract.
- The entity filter is presence only. A field value may change while the component remains present; check it inside the handler.
- An override of a missing handler is ignored, and an override that skips `func(ev)` suppresses the rest of that handler chain. Both are hard to debug; verify the exact handler name on the event page.
- The docs and source disagree about override call order; only rely on ordering that the source and docs both establish, and test with two overrides in a controlled mod if it matters.
- Runtime registration is rejected. Register during load and keep handler code cheap / bounded on every tick.

## Open questions

- Is a nil handler name actually accepted in a game run despite the source's table indexing? This is an explicit docs/source conflict; a load probe using a generated handler name would settle it.
- Which override executes first in-game when two overrides have different sequences? Source wrapping suggests highest sequence is entered first, while the overview prose says higher sequence executes last. A two-override test would settle the call order.
- The complete list of built-in events, order keys and parameters was not enumerated here. Use the generated event pages or `docs.py toc events/`.
- No live multi-mod ordering or invalid-handler validation experiment was run for this topic. The packaged-mod gating of `getInvalidHandlers` is a source observation only.

## Official-mod examples (v0.14.0 — static source review only)

- **Schema order keys are an extension point (HyperRando).** Enemy pre hook is `entitySchemaLoadEnemy` order `randomizer` seq 1; the mutation post hook is order `postProcess` seq −1000 (before default seq-0). Item hooks are `common` seq 1 and `itemBans` seq 1000. Recursive hybrid merges fire only the named subselector `event.entitySchemaLoadNamedEnemy.fire(tempEv, enemyType)`, not the full pipeline. [HyperRando study](../../official-mod-studies/hyperrando.md)
- **Two custom buses (RC).** `orderedSelector.new(event.RC_initSteps, {'init','clearCache'})` collects steps and `enumSelector.new(event.RC_doStep)` dispatches by ID. `rcStep.new(page)` gives `sequence=page*1000`; duplicate names get suffixes, and `do return end` chapters never register. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: overview/#events, #event-handler-registration, #event-types, #ordering, #filtering, #objectholder-events, #firing-events, #event-overrides; event listing pages (`events/turn/`, `events/object/`, `events/holder/`, `events/level/`, `events/mod/`).
- Lua: scripts/core/EventRegistry.lua:65-83, 123-279; scripts/system/events/Events.lua:11-90, 130-168; scripts/system/events/EntitySelector.lua:10-70; scripts/system/events/EnumSelector.lua:9-60; scripts/necro/game/object/ObjectSelector.lua:1-179; scripts/necro/game/object/ObjectEvents.lua:1337-1361; scripts/system/mod/ScriptMetaInfo.lua:53-89.
- Cross-check: [Filters](filters.md), [Components](components.md), [Interoperability](interoperability.md), [scripting-contract.md](../../scripting-contract.md), [modding-walkthrough.md](../../modding-walkthrough.md).

Related: [Filters](filters.md) · [Components](components.md) · [Interoperability](interoperability.md) · [Topic index](../../topic-index.md)
