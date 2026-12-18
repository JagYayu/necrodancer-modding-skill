---
topic: audio
title: Audio
group: technical-concepts
coverage: covered
---

# Audio

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Sound-effect playback, per-turn sound de-duplication, voice/music channel categories, music layers and scaled music time. The entry points are `necro.audio.Sound`, `necro.audio.Music`, `necro.audio.AudioChannel`, `necro.audio.Beatmap` and `necro.audio.TimeScale`. Audio is client-side presentation: it does not decide damage, turns or drops. Add gameplay logic to the simulation events, never to audio callbacks.

## Verified notes

### `Sound` — enums and the play pipeline

- Enums (scripts/necro/audio/Sound.lua:29-44): `Sound.Suppression` is a bitmask `{DEFAULT=1, SEEK=2, INSTANT_REPLAY=3, GAME_STATE_RESET=4, CUTSCENE=5, REPLAY_SKIP=6}`; `Sound.Port` is `{GLOBAL=0, MUSIC=1, PERSONAL=2}`; `Sound.Tag` is `{ENTITY_LOOP=1}`; `Sound.ID_NONE = 0` (L28).
- `Sound.play(soundGroupOrFile, x, y, soundData)` accepts a sound-group name, a table with `.sound`, or a string containing `/` which is treated as a file. Empty string returns; anything else logs `"Invalid sound group: %s"` (Sound.lua:360-379). `Sound.playFromEntity(soundGroup, entity, soundData)` sets `deduplicationID = entity.id` and `channel = entity`, then calls `play` with the entity's position (L381-387). `Sound.playIfFocused` requires `focus.check(entity, focus.Flag.SOUND_PLAYBACK)` and defaults the port to `PERSONAL` (L389-399). `Sound.playUI(soundGroup, soundData)` sets `ui=true`, `noFilter=true`, `channel=CONTEXT_MENU` by default and `port=PERSONAL`, and calls `addPendingSound` directly (L408-417). `Sound.playFile`, `getByTag`, `setVolume`, `setPosition`, `getAudioSource`, `isPlaying`, `getPlaybackTime`, `stop` are at L401-469.
- Every non-UI sound goes into a per-turn list. The identity is `"<file|group>;<deduplicationID or deduplicationID-settings or x;y>"` plus `delay * 20` when `soundData.delay` is set; an existing identity fires the `event.soundReplay` handlers and returns the existing ref ID instead of starting a new source (Sound.lua:313-358,574-586). Duplicate sounds inside a turn can therefore be free. `Sound.setDeduplicationID(id)` sets the global default (`id == 0` clears it), `getDeduplicationID()` returns it or 0 (L105-115). `turnSoundLists` is a 20-entry circular buffer; `Sound.getActiveSoundsForTurn(turnID)` returns the table or `{}` (L92,537-539).
- `soundData.unique` de-duplicates while the referenced sound is still pending or playing: if `uniqueSounds[identifier]` resolves to a live source, the new play is suppressed and the old ref reused (L680-694). This is independent of the per-turn de-duplication.
- Defaults applied by the `event.soundPlay` handlers: `volume=1`, `groupVolume = (group.volume or 1) * audioChannel.getVolume(channel)`, `delay += group.delay`, `pitch=1`, `attenuation=8`, `time = timer.getGlobalTime() + delay`; `roomPitch` multiplies `pitch` by `room.getTempoMultiplier()` unless `ui` is set or the `pitchByRoomSpeed` setting is off (Sound.lua:641-660). `pitchByRoomSpeed` defaults to true; its description says sound effects are pitched according to replay playback speed (L84-90).
- Suppression: `Sound.startSuppression(type)` / `stopSuppression(type)` mask/unmask the bitmask; `isSoundPlaybackSuppressed()` is `fastForward.isActive() or soundSuppression ~= 0` (Sound.lua:303-305,489-495). While suppressed, `playGameSound` returns `Sound.ID_NONE` (L313-316). Built-in flows use the suppression names for seeks (ReplaySeek), instant replay, replay skip, cutscene and game-state reset (Sound.lua:610-631, etc.).
- Rollback: `startRollback()` sets `rollbackActive`; while active, the `event.turn` handler marks the current turn's sounds `rollbackStop = true` (L574-586). `stopRollback()` then stops those not marked `ignoreRollback` and sets their source id to `audio.NULL_SOURCE` (L471-487); `event.soundReplay` unmarks them when the same sound is replayed (L706-708). The overview's rollback-artifacts section notes animations and sounds track whether they have been played within each turnID to avoid restarting during resimulation (docs: `overview/#rollback-artifacts`).
- Volume/config helpers: `sound.scaleVolume(value) = (10^value - 1)/9` (L117-121); `soundVolume` is `settings.user.percent` default 0.7 (`audio.sound.volume`); `enableAsyncLoading` defaults to `config.osDesktop`; `setSoundVolume`/`getSoundVolume` and `setAsyncLoadingEnabled`/`isAsyncLoadingEnabled` are at L497-515. `setFilter`/`getFilter` are at L517-539 and `updateListeners` reads `focus.Flag.SOUND_LISTENER` entities (L541-557); `updateGroupVolumes` recomputes `groupVolume * audioChannel.getVolume(channel)` (L559-567).

### `Music` — time, layers and moods

- `Music.getMusicTime()` returns `max(0, musicTime)`, and `musicTime` is updated from `getScaledMusicTime() = timeScale.getTimeAndScale(continuousClock.getTime())` (scripts/necro/audio/Music.lua:200-202,261-294,794-796). `getRawTime()` is `max(0, continuousClock.getTime())`; `getEffectivePitch()`, `getClockDrift()`, `getMusicLength()`, `isSongEndReached()`, `isMusicLooping()`, `getMusicLoopStart()`, `isActive()`, `isPaused()`, `ignoreSkip()` are simple reads (L812-850). `isSongEndReached()` is `audio.isAvailable() and not musicLooping and musicTime >= musicLength` (L828-830).
- `Music.setMusicTime(time, soft)` sets `musicTime` and resyncs sources unless `soft`; it also sets `continuousClock` from `timeScale.getRawTimeForScaledTime(time)` (L798-810). Do not call this to synchronise gameplay; use `turn` time / `TimeScale` for anything deterministic.
- `Music.setMusic(params, crossfade)` takes the song parameter table passed to `soundtrack.getTrack(params)`, parses the track's beatmap file, loops layers where `track.layers[i].file` is set, and fires the `event.musicPlay` selector with `{crossfade, offset=track.offset, track}` (L564-630). Track flags read by the source: `loop`, `loopStart`, `ignoreSkip`, `volume`, `offset`, `originalBeatmap` (L587-594,622-628). `getParameters()` returns the current params (L632-634).
- Layer API: `getLayerCount()` = `#musicLayers`; `getLayerData(index)`; `getLayerType(index)`; `setLayerVolume(index, volume)`; `getLayerVolume(index)` (0 if missing); `setLayerTimeOffset(index, timeOffset)` (resyncs offset playback); `getLayerTimeOffset(index)`; `setFilter(getFilter)`; `setLayerFilter(index, filter)` (L724-792). Layers are created with `audio.createStreamingSource(layer.file)`, `volume` defaults to 1, and `audio.setLoop(source, true, musicLoopStart, layerLength or musicLength)` (L440-464). `reloadLayers()` rebuilds streaming sources after asset changes (L522-538).
- `Music.FocusMuteMode` enum: `ALWAYS=1`, `IN_GAME_ONLY=2`, `MENUS_ONLY=3`, `NEVER=4` (L30-54); `musicVolume` is a user percent default 0.5; `focusMuteMode` defaults to `MENUS_ONLY` (L62-90). `pauseMusic()` pauses all sources, `continuousClock` and marks `musicPaused`; `resumeMusic()` resumes and re-computes `musicTime = getScaledMusicTime()` (L852-877).
- Music is connected to the replay/instant-replay state in `Music.lua:211` and `MusicLayers.lua:88`, and is paused/unpaused by `gameStatePause`/`gameStateUnpause` (L921-935). Its clock is presentation state.

### `AudioChannel` — categories and volumes

- `AudioChannel.Flag` is a bitmask with values such as `CONTEXT_MENU=1, VOCALIZATION_ANY=2, VOCALIZATION_SPEECH=3, NETWORK_REMOTE=4, IMPORTANCE_LOW=5, IMPORTANCE_HIGH=6, VOLUME_QUIET=7, VOLUME_LOUD=8, DURATION_LONG=9, DURATION_LOOP=10, SOURCE_PLAYER=11, SOURCE_ENEMY=12, SOURCE_MINIBOSS=13, SOURCE_BOSS=14, SOURCE_ANNOUNCER=15, SOURCE_ITEM=16, SOURCE_TRAP=17, SOURCE_TILE=18, SOURCE_OBJECT=19, EVENT_ATTACK=20, EVENT_ACTION=21, EVENT_HIT=22, EVENT_DEATH=23, EVENT_ROAR=24, EVENT_GROOVE_CHAIN=25, EVENT_SPELL=26` (scripts/necro/audio/AudioChannel.lua:30-57).
- A channel may be a numeric mask or an entity/table with an `.audioChannel.mask` field: `audioChannel.resolve(channel)` returns the number or the mask (L445-453). `sound.playFromEntity` sets `soundData.channel = entity`, so per-entity channel components work (Sound.lua:381-386). `important` adds `Flag.IMPORTANCE_HIGH` (L336-338).
- Volume is computed from `Settings`: `channelVolumes` (`settings.user.table` id `audio.channel.volumes`) and `customVolumeRules` (id `audio.channel.customVolumeRules`) plus `AudioChannel.VolumeSetting` definitions (many names), using include/exclude bitmasks; `audioChannel.getVolume(channel)` caches the result and `setMultiplier`/`getMultiplier` update per-setting factors (AudioChannel.lua:20-29,467-566). Do not assume a dB unit — it is a scalar multiplier resolved by this code.
- The game's sound groups (`soundGroups.select(group)`, `soundGroups.get(group)`) supply `.channel`, `.volume`, `.delay` which the `event.soundPlay` handlers fold into the sound entry (Sound.lua:632-654).

## How to do it

1. Prefer a built-in sound component or `Sound.playFromEntity(group, entity, soundData?)` for positional SFX; `Sound.playUI(group, soundData?)` for menus. Pick an existing group from the snapshot (e.g. `UIUnpauseCount` is used by scripts/necro/client/Countdown.lua:109).
2. Use `Sound.setDeduplicationID(id)` when many entities trigger the same group in one turn, or pass `{unique = true}` to allow only one live playback per group/file (Sound.lua:109-115,680-694).
3. For music layers, use only `Music.*` after `setMusic` starts a track; indices are 1-based layer positions and may change when the track changes (L724-792).
4. Keep audio out of the simulation: read `Sound.getActiveSoundsForTurn(turnID)` or `Music.getMusicTime()` only for presentation decisions.
5. Use `Sound.startSuppression(Sound.Suppression.SEEK)` / `Sound.stopSuppression(Sound.Suppression.SEEK)` as a matched pair and always stop with the same type; do not call `Sound.resetGameSounds()` from normal gameplay.

## Minimal example

```lua
local Sound = require "necro.audio.Sound"

-- call from a gameplay handler with an entity in scope (static sketch, not run in-game)
local ref = Sound.playFromEntity("UIUnpauseCount", entity, { volume = 0.5 })
if ref ~= Sound.ID_NONE then
  -- optional follow-up: Sound.setVolume(ref, 0.25); Sound.stop(ref)
end
```

The group name `UIUnpauseCount` appears in `scripts/necro/client/Countdown.lua:109`; `playFromEntity`'s signature and return-ID behavior are from Sound.lua:381-387 and 313-358. No audio was played for this research pass.

## Pitfalls and review checks

- Do not use `Music.getMusicTime()` or a Timer to decide gameplay: music time is scaled presentation time (Music.lua:200-202,261-294); turn logic belongs in `event.turn` and [Timing](timing.md) helpers.
- A suppressed `Sound.play` returns `Sound.ID_NONE` and does not create a source (Sound.lua:313-316); check the return only if you need the ref.
- `Sound.playUI` bypasses the per-turn de-dup list by calling `addPendingSound` directly (L408-417), so repeated UI calls in one frame can stack unless you dedupe yourself.
- De-duplication identity is based on group/file plus `deduplicationID`/position plus delay (L324-332); two different positions can both play, and a `soundData.deduplicationID` overrides the default.
- Balance `Sound.startSuppression` with `stopSuppression`; nested suppressions of the same type use a bitmask, and a stuck bit silences all game sound until `resetGameSounds` (L489-495).
- Do not call audio at load time (top-level script): it must run from a runtime event. Audio is also client-only presentation; a dedicated server has no audio output.
- `pitchByRoomSpeed` (default true) means replay speed changes pitch; set `soundData.ui` or turn the setting off for non-pitched UI (L656-660,84-90).
- `AudioChannel.resolve` ignores tables without an `audioChannel` field and returns nil; `channel` then becomes 0 (L445-453; Sound.lua:334-338).

## Open questions

- The complete sound-group catalogue was not enumerated here; group names come from the bundled scripts and data (e.g. Countdown.lua:109).
- Most `Sound`/`Music` functions have generated docs signatures but no prose (docs: `modules/necro.audio.Sound/`, `modules/necro.audio.Music/`). Behavior above is source-reviewed.
- No live playback test was run for this pass; volume/pitch effects and suppression are source-reviewed only.
- The `AudioChannel.VolumeSetting` list is long; only its mechanism and the `Flag` values are summarized. Read AudioChannel.lua:77-443 for the complete set.

## Official-mod examples (v0.14.0 — static source review only)

- **Rollback-safe SFX pattern (RC, talk-level).** Per-turn sound IDs outside snapshot state; while rolling back mark pending sounds, keep playback if re-triggered, and cut unmatched flagged sounds after re-simulation. [RC study](../../official-mod-studies/rc.md)
- **Local car audio (Drift).** Two looping audio sources per player; pitch/volume follow car speed and `Settings.user.percent carVolume`; `soundLoops` is plain Lua and stopped/reset per level. [Drift study](../../official-mod-studies/drift.md)
- **Voice-name validation (HyperRando).** Checks a candidate name with `soundGroups.isValid` before assigning voice components; its repair routine clamps `audioLoop.volume=0.1`. [HyperRando study](../../official-mod-studies/hyperrando.md)

## Sources read

- Manual: `modules/necro.audio.Sound/`, `modules/necro.audio.Music/`, `modules/necro.audio.AudioChannel/`, `modules/necro.audio.TimeScale/`, `modules/necro.audio.Beatmap/`.
- Lua: `scripts/necro/audio/Sound.lua` (1-125, 178-287, 285-430, 465-720); `Music.lua` (1-140, 240-320, 424-666, 714-888); `AudioChannel.lua` (1-130, 440-568); `scripts/necro/client/Countdown.lua` (108-127).
- No game log/observation for this pass.

Related: [Beatmap](beatmap.md) · [Timing](timing.md) · [Animations](animations.md) · [Topic index](../../topic-index.md)
