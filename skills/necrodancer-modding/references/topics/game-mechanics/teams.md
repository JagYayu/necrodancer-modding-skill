---
topic: teams
title: Teams
group: game-mechanics
coverage: covered
---
# Teams

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The team identity attached to an entity and the hostility rule built on it: `Team.Id`, `Team.getTeam`, `Team.setTeam`, `Team.isHostile`, the `team` component and the `teamChange` event. Attack-target filtering is on [Attackability](../game-mechanics/attackability.md); damage and rewards are on [Damage](../game-mechanics/damage.md).

## Verified notes

- **Ids (source-reviewed).** `Team.Id` is an enum with `NONE 0`, `PLAYER 1`, `ENEMY 2`, `FRIENDLY_FIRE 3` (`scripts/necro/game/character/Team.lua:8-13`; `docs: modules/necro.game.character.Team/#enum-Id`). `FRIENDLY_FIRE` is documented as the temporary team used when a player inflicts friendly fire on another player in co-op.
- **Loose inputs are accepted.** `getTeam(value)` returns a number (an id) unchanged; for a table it returns `entity.team and entity.team.id or team.Id.NONE`; anything else yields `NONE` (`Team.lua:15-23`). `setTeam` and `isHostile` call it on their arguments, so passing an id or an entity both work.
- **`isHostile` has a deliberately simple rule.** It compares the two ids and returns `id1 == team.Id.NONE or id1 ~= id2` (`Team.lua:38-42`). `NONE` is therefore hostile to every team, including another `NONE`; two entities of the same non-NONE team are not hostile; two different ids are (so `FRIENDLY_FIRE` is hostile to both `PLAYER` and `ENEMY`).
- **`setTeam` fires an event instead of writing the field.** When the resolved id differs from the current one, `Team.setTeam(entity, teamId)` fires `objectEvents.fire('teamChange', entity, {teamID = teamId, prevTeamID = prevTeamID})` (`Team.lua:25-36`). The write happens in `changeTeam`, an `objectTeamChange` handler with filter `team` and order `team`: it assigns `ev.entity.team.id = ev.teamID` (`Team.lua:44-49`). Only entities that have a `team` component receive the event, and only a changed id produces an event.
- **`team` component (docs).** `id` is a protected integer defaulting to 0; use `Team.setTeam`. The docs state that entities without a team are hostile to every entity including themselves, and that id `NONE` is treated the same as not having a team (`docs: components/necro.game.data.component.character.AttackComponents/#comp-team`).
- **Consumers.** `Attack.isAttackable` adds `team.isHostile(attacker, target)` unless the attack carries `IGNORE_TEAM` (`Attack.lua:67`). `Damage.explosiveSafety` suppresses explosive damage when the target is not hostile (`Damage.lua:136-144`). These are the two main reads found; the team component is not itself a damage multiplier.
- **Separate friendly-fire protection.** `friendlyFireProtection` is its own component, documented as preventing this entity from being damaged by other entities in the same team. It is not a Team module function and should not be conflated with `Team.isHostile` (`docs: components/necro.game.data.component.character.AttackComponents/#comp-friendlyFireProtection`).
- **`teamChange` payload.** The event is fired on the entity (`objectEvents.fire`), and carries both `teamID` and `prevTeamID`; a handler can use the previous value to undo or log transitions. The `changeTeam` handler has order `team`, so a handler at a later order sees the new id in `entity.team.id`.
- **No game-observed claims.** This page is docs-declared and source-reviewed; no run was executed.

## How to do it

1. Give an entity a `team` component in its schema, then call `Team.setTeam(entity, Team.Id.PLAYER)` (or another id). The helper needs the component to exist; it does not attach one to an entity that has none.
2. To test hostility use `Team.isHostile(attacker, victim)`, not a hand-written id comparison: it handles `NONE` for you.
3. To react to a team change use `event.objectTeamChange.add('myModId', {filter = 'team', order = 'team'}, fn)` or a later order and read `ev.teamID` and `ev.prevTeamID`. Remember the write happens inside the built-in handler at order `team`.
4. For a permanent policy, prefer a `remove`/`add` mask component through the `objectUpdateAttackability` event over repeatedly calling `isHostile` from scratch; those mechanics belong to [Attackability](../game-mechanics/attackability.md).

## Minimal example

```lua
local Team = require "necro.game.character.Team"

-- Source-inferred shape, not run in-game.
Team.setTeam(entity, Team.Id.PLAYER)
if Team.isHostile(entity, other) then
    -- same non-NONE team is friendly; NONE or a different id is hostile
end

event.objectTeamChange.add("myModTeamLog", { filter = "team", order = "team" }, function(ev)
    -- ev.teamID is the new id, ev.prevTeamID the previous one
end)
```

## Pitfalls and review checks

- `NONE` does not mean neutral. `Team.isHostile(Team.Id.NONE, Team.Id.NONE)` is true, and an entity with no team component behaves the same way. This is the source of many 'why can this hit me?' questions.
- Do not assign `entity.team.id` directly in normal code. It skips `teamChange`, leaves listeners out of sync and (per the docs) is a protected field; use `Team.setTeam`.
- `setTeam` does nothing when the id is unchanged, so a handler that relies on a 'reassert team' event must check current state itself.
- Having no `team` component is different from having `team = {}`. For a newly spawned entity add the component explicitly; `setTeam` alone is not a component installer (this is inferred from the filter and the missing fallback write).
- `isHostile` is symmetric in its id comparison, but `explosiveSafety` and `Attack.isAttackable` have asymmetric arguments (attacker, target). Keep the parameter order from the event or docs.
- The docs' `team` description says entities without a team are hostile to every entity including themselves — that is intentional; do not 'fix' it with `NONE` handling.
- No test validated a same-team attack denial end to end; that the predicate is consulted follows from the source read.

## Open questions

- The friendly-fire co-op flow (when `FRIENDLY_FIRE` is actually assigned, and how protection is toggled) was not read; only the id's documentation is quoted.
- No game run; all statements are docs-declared and source-reviewed.
- Other places that read team (AI targeting, followers) were not enumerated beyond the two reads above.

## Sources read

- Docs: `modules/necro.game.character.Team/` (`#enum-Id`, `#func-getTeam`, `#func-setTeam`, `#func-isHostile`); `components/necro.game.data.component.character.AttackComponents/#comp-team`; `#comp-friendlyFireProtection`.
- Source: `scripts/necro/game/character/Team.lua:1-51`; `scripts/necro/game/character/Attack.lua:64-68`; `scripts/necro/game/system/Damage.lua:136-144`.
- Wiki: not used for this page.
- Related: [Attackability](../game-mechanics/attackability.md), [Damage](../game-mechanics/damage.md), [Kill credit](../game-mechanics/kill-credit.md).
