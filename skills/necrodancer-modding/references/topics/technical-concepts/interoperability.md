---
topic: interoperability
title: Interoperability
group: technical-concepts
coverage: covered
---

# Interoperability

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Conventions for coexisting with other mods: namespaces and automated prefixing, ordered event hooks, the public loaded-mod and compatibility checks, and the APIs that are explicitly internal and must not be called from a mod. Use this before writing any optional integration or shared hook.

## Verified notes

- **Start with the internal/public boundary.** The Synchrony docs mark `system.mod.ModLoader`, `necro.mod.Mods`, `system.mod.ScriptMetaInfo`, `system.debug.Deprecation`, `necro.mod.ModDependency`, `necro.mod.ModApproval` and `necro.mod.SessionMod` with: "Info This module represents an internal API, and is not available for use in mods." Do not `require` or call any of them from mod code. Their source is useful evidence for how the loader behaves, but not a supported mod interface. Evidence: docs: modules/system.mod.ModLoader/, necro.mod.Mods/, system.mod.ScriptMetaInfo/, system.debug.Deprecation/, necro.mod.ModDependency/, necro.mod.ModApproval/, necro.mod.SessionMod/. The old advice to call `ModLoader.isLoaded` was wrong and is replaced below.
- **Module globals are not shared across mods.** Each module has its own globals (`docs: overview/#global-vs-local-variables`). Cross-mod coordination must use a named event contract or another published API, not a bare global that happens to share a name. Event handler names are automatically prefixed `<ModNamespace>_<HandlerName>` and must be unique per event; enum extensions and registered component names are namespace-prefixed too (see [Events](events.md), [Enumerations](enumerations.md), [Components](components.md)).
- **Namespace collisions are an engine-level failure.** The internal loader raises `Conflicting namespace '%s': used by mods '%s' and '%s'` when two loaded mods claim one namespace (`scripts/system/mod/ModLoader.lua:700`). The internal helper `ScriptMetaInfo.validateAndPrefix` rejects a foreign prefix (`Invalid identifier ...`) and `prefixWithNamespace` is idempotent (`scripts/system/mod/ScriptMetaInfo.lua:53-89`). Use your own namespace and the normal registration calls (which prefix for you); do not hand-prefix or borrow another mod's prefix.
- **The public loaded-mod predicate is `GameMod.isModLoaded(name)`.** The generated docs page for `necro.game.data.resource.GameMod` has no internal-API warning. Source `scripts/necro/game/data/resource/GameMod.lua:41-43` returns `modLoader.isLoaded(name)`, which checks the loaded-mod table by name (`ModLoader.lua:507-509`). The generated page gives no parameter/body detail, so call it with the mod's loaded name (the name used by the loader), not a display title or folder guess. It is an existence check only; it is not a version, dependency or feature API. No public API for enumerating loaded Lua mods or reading another mod's metadata was found in the docs here.
- **`GameMod.isPermissive()` is the documented PC-only compatibility check.** The docs say it is true on PC in single-player and non-cross-play multiplayer and false in sessions joinable by a console; it is always false on console. It is safe to call at load time and is guaranteed synchronized in regular multiplayer. It can be used to limit certain types of modded content to PC-only sessions; read the page's replay caveat. Evidence: docs: modules/necro.game.data.resource.GameMod/#func-isPermissive; source `GameMod.lua:45-47` is `config.modPermissive and modLoader.isLoaded('Permissive')`.
- **No public interop registry exists.** No dedicated interop page or sanctioned API to register/query the capabilities of arbitrary mods was found in the 680-page manual. Treat any cross-mod integration as an explicit contract that the other mod publishes (for example a documented event or a documented setting). Names and payload fields must come from that mod's own docs/source for the exact version; they are not covered by the engine manual. A cross-mod `require` of another mod's module path is not documented and is not recommended as an implicit API.
- **Mod lifecycle events are documented hooks.** `events/mod/` lists `modFilterChange`, `modLoaded`, `modUnloaded`, `modsChanged`, `networkModMismatch`, `networkModUpdate`, and the mod-portal events `modPortalDeleted`, `modPortalDownloadCompleted`, `modPortalReady`, `modPortalSubscribe`, `modPortalUnsubscribe`. The pages expose handler/order tables only; their payloads were not reviewed in depth here. They are the public place to react to mod-state changes; do not read internal loader tables.
- **Event order and overrides are a courtesy contract.** Order is order-key first, then sequence ascending, then modded before built-in at equal sequence, then load order, then handler name (`docs: overview/#ordering`). Consume only order keys documented on the event page and use small sequence offsets. Overrides (`event.<Name>.override(existingHandlerName, {sequence=N}, function(func,ev) ... end)`) exist, but they must name an existing handler, an unknown name is silently ignored and the documentation warns they are unstable. Prefer composing handlers to replacing another mod's handler. See [Events](events.md) for the source-reviewed order and the docs/source conflict about override call order.
- **Version compatibility helpers are not mod-version APIs.** `Netplay.isVersionCompatible(versionRemote, versionLocal)` is documented as returning `boolean|nil` with no internal banner (docs: modules/necro.network.Netplay/#func-isVersionCompatible). Source (`scripts/necro/network/Netplay.lua:253-310`) parses a version of the form major.minor.patch with an optional `-`/`.` + letter + build suffix (otherwise 0.0.0.0), returns `(true, nil)` when equal; on a major/minor/patch difference returns false plus whether the remote part is lower; a build-only difference returns true plus whether the remote build is lower. It checks game/build compatibility, not the version of a mod. `splitVersion` is the source helper used for parsing.
- **Deprecation helpers are internal.** `system.debug.Deprecation` has `warn`/`mark` in source (`scripts/system/debug/Deprecation.lua:1-33`, warn de-duplicates via a warned table), but the docs mark the module internal. Do not call it from a mod; log your own deprecation notice.

## How to do it

1. Give the mod one unique namespace; let the loader prefix handler names, registered component names and enum extension keys. Never spell another mod's namespace yourself.
2. Make optional integration soft: test the documented `GameMod.isModLoaded("OtherMod")` before enabling the option, and gate PC-only content with `GameMod.isPermissive()` as its docs prescribe. If the other mod must be present, state that as an explicit dependency in your own documentation instead of failing at load in a shared game.
3. Publish and consume a named event contract rather than reaching into another mod's globals or modules. Use only documented event order keys, small sequences, and no override unless absolutely necessary.
4. Do not enumerate or manipulate mods through `ModLoader`, `Mods` or `ScriptMetaInfo`; they are marked internal. If you need data the public API does not expose, document the limitation rather than wiring to internal tables.
5. Use `Netplay.isVersionCompatible` only for game/build gating if you need it; it is not a substitute for a mod's own API/version contract. Test your mod both with and without the optional companion mod.

## Minimal example

```lua
local GameMod = require "necro.game.data.resource.GameMod"

if GameMod.isModLoaded("OtherMod") and GameMod.isPermissive() then
    -- Enable optional compatibility here. Require only your own module
    -- and rely on the contract that OtherMod documents.
    print("OtherMod compatibility enabled")
end
```

`GameMod.isModLoaded` source `GameMod.lua:41-43`; `isPermissive` docs modules/necro.game.data.resource.GameMod/#func-isPermissive and `GameMod.lua:45-47`. Not run; the "OtherMod" name is illustrative and must be the name the loader uses.

## Pitfalls and review checks

- Do not copy the old `require "system.mod.ModLoader"` example. That module is explicitly internal and not available for use in mods. The public predicate is `GameMod.isModLoaded`.
- A display name, folder name or locale name is not necessarily the loaded-mod name. Verify the argument against the target mod's distribution/metadata.
- `GameMod.isModLoaded` is a boolean existence check; it does not tell you whether the other mod is enabled in a particular mode, whether it is compatible, or whether its handler runs first.
- `isPermissive()` is not a general difficulty or mod permission check. It exists to limit PC-only content in sessions a console cannot join; read its replay caveat.
- Do not assume that every mod is loaded by the time an early load-time hook runs, or that listing is stable during a reload. No timing guarantee is stated for `isModLoaded` on its generated page; verify the call site.
- An override of another mod's handler survives only while that handler name exists and behaves the same. Pin it to a version and fail politely when the source changed.
- Module globals are private; a shared global name is not a contract. Use events or the other mod's documented API.
- Treat version numbers as game/build compatibility only; do not compare another mod's semantic version with `Netplay.isVersionCompatible`.

## Open questions

- No public API was found to enumerate loaded Lua mods, resolve another mod's namespace, or read its metadata. Whether a supported path exists outside the docs read here is unresolved; do not substitute an internal module for it.
- Timing of `GameMod.isModLoaded` during load and reload, and its behaviour on clients in a network session, are not documented on its page. A two-mod load test would settle them.
- The payload fields and selector families of `events/mod/` lifecycle hooks were not reviewed. Read the individual generated event pages before subscribing.
- No interop test with a second installed mod was run for this page; all behaviour above is docs- and source-reviewed.

## Official-mod examples (v0.14.0 — static source review only)

- **Soft optional dependency (HyperRando).** Uses `pcall(require, 'Ping.Ping')` at load and registers Ping markers only when it succeeds; `dependencies` is empty. It still assumes Ping's asset paths when the optional branch is active — feature-gate registrations, not just the require. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: overview/#event-handler-registration, #ordering, #event-overrides, #global-vs-local-variables, #filtering; modules/necro.game.data.resource.GameMod/ (#func-isModLoaded, #func-isPermissive); modules/necro.network.Netplay/#func-isVersionCompatible; docs module headers for system.mod.ModLoader/, necro.mod.Mods/, system.mod.ScriptMetaInfo/, system.debug.Deprecation/, necro.mod.ModDependency/, necro.mod.ModApproval/, necro.mod.SessionMod/; events/mod/ listings.
- Lua: scripts/necro/game/data/resource/GameMod.lua:41-47; scripts/necro/network/Netplay.lua:253-310; scripts/system/mod/ModLoader.lua:495-551, 700-739; scripts/system/mod/ScriptMetaInfo.lua:53-89; scripts/system/debug/Deprecation.lua:1-33.
- Cross-check: [Events](events.md), [Enumerations](enumerations.md), [Networking](networking.md), [walkthrough](../../modding-walkthrough.md).

Related: [Events](events.md) · [Enumerations](enumerations.md) · [Networking](networking.md) · [Topic index](../../topic-index.md)
