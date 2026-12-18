# Live edit, reload, and log watching

This is the fast loop for an **unpacked mod** while the game is running. It is documented by the official overview (`overview/#live-reloading-and-variables`) and field-confirmed in the 2026-12-18 Aftertone acceptance.

**Live reload is not a persistence test.** A hot reload can work in this boot while the mod is silently absent after a full exit and relaunch. Finish with the [persistence check](#persistence-is-a-separate-check-field-confirmed).

## What Synchrony says happens

- Synchrony watches the filesystem for Lua file changes in **currently loaded unpacked mods** on Windows and Linux. It applies almost any Lua change to a running game while keeping as much state as possible (official overview, “Live-reloading and variables”).
- macOS has no file observer: use the documented **Shift+F7** manual full script reload there. On any platform, if auto reload did not happen, try Shift+F7, then toggle the mod or restart.
- Reloading a module also reloads scripts with load-time dependencies on it. Local (transient) values reset to their declarations; globals that were assigned at load time are persisted across reloads by Synchrony (overview, same section). Do not rely on old locals surviving a reload.
- `mod.json` should be edited before the mod is loaded; for structural changes or new files, confirm in the mod list and reload/restart rather than assuming the file watcher picked them up.

## Loop (one edit → one observation)

1. **Install once and enable once.** The live loop needs an unpacked folder under the live mods root: `python scripts/install_mod.py <workspace-mod-folder>`. In the game use **Customize → Mods** and enable it; this is the step that makes the folder “loaded”. Then confirm the log line from your script (for the example: `NecroSkillDemo: registered NecroSkillDemo_RingOfEmbers`). `source.py where` prints the live mods/log paths, or pass `--log`.
2. **Start a tail as a background job** (it first prints the last lines, then follows appended output; it only reads):
   ```text
   python scripts/tail_log.py --lines 30 --pattern "MyMod|error|Error|reload|Reload" --timeout 120
   ```
   Use `--once` for a one-off look. A larger `--timeout` or no timeout leaves it following until stopped. `tail_log.py` starts at the log’s current byte offset, so old lines do not hide your new test.
3. **Change one small thing in the .lua and save.** Wait a moment. If the change is observed, the tail prints new lines; if a reload fails, capture the **first** error line. Search it with `source.py search "<exact message>" --scope scripts --context 1`, then inspect the cited file.
4. **If you changed a registration or handler**, the new top-level definition should run on reload. Re-enter a single spawn check if needed. Do not make a chain of speculative edits: if the same error repeats three times, stop and report the exact log line.
5. **New file or changed manifest?** If there is no reload, or you added a Lua file, check mod.json `api.scriptPath`, toggle the mod in the menu, or restart. The file watcher applies to already-loaded unpacked mods.

## Persistence is a separate check (field-confirmed)

In Aftertone, Lua smoke tests and a live reload both succeeded, but a full restart silently dropped the mod with no Lua `[error]` line. The enabled list is stored in more than one place: the device-level `SynchronyOptions.lua`, the active per-user `SynchronyUser_<SteamID>.lua`, and the older `userconfig.json`. If one store is stale, startup leaves the mod out of the target list. A running game can also overwrite files on exit from its in-memory list, so restoring one file while it runs is not a fix.

- **Use the in-game switch** (**Customize → Mods**) and then fully exit and relaunch. Do not hand-edit the lists. If you must restore, close the game first, keep a verified whole-file backup and cover every active store — never splice text into a config file. See [preflight.md](preflight.md) §5.
- **Read-only diagnosis:** run `python scripts/enable_diagnostic.py Aftertone` (use any exact mod name; `--help` for options). It reads the relevant stores, compares the newest per-user file, shows whether the mod is PRESENT and its version/package, then prints the latest `[ModLoader] Mounting` / `Unmounting mod` state and later error lines for that mod. A missing mount with no traceback commonly means “not in the target enabled list”, not a Lua bug.
- Confirm once more after the fresh boot: `Mounting unpacked mod <Name> v...` plus your registration print. A successful reload is not a substitute for that line. `enable_diagnostic.py` is static evidence about files; the log is load evidence; neither tests gameplay.

## Debug console (optional, single-player)

- The setting is **Enable debug console** (ID `debugConsole.enabled`; default OFF). Set it to ON/SINGLE_PLAYER; the setting is per-run and can disable leaderboards for that session. The first use may warn; enter the command again (source: `scripts/necro/debug/DebugEval.lua:33-40,74-117`).
- **Hold Shift and press F4** — `Shift+F4`, not F4 alone. DebugKeys processes these keys only while Shift is held or `debug.keys.enabled` is true (`scripts/necro/debug/DebugKeys.lua:66-90,172-179`); the v0.1 note that said F4 was missing this gate. This exact Shift+F4 path worked in the 2026-12-18 live acceptance.
- Spawn the new entity next to the player in a disposable run: `spawn("NecroSkillDemo_RingOfEmbers", 1, 0)` (relative x=+1,y=0; single-player only). Source: `scripts/necro/debug/DebugCommands.lua:147-165`; console exposure in `DebugEval.lua:48-59`.
- The console is for **testing the entity**, not proof of normal loot distribution or balance. For no-console runs, use the game UI; do not try to modify the config file as a substitute for the in-game enable step (that path failed during our investigation).

## Log cheat lines

- `python scripts/source.py where` → auto-discovered dump, mods, log and exe plus whether the bundled dump and signatures are available. Add `--write` only if you want to cache them in the gitignored machine-local `local_paths.json`; discovery needs no saved file.
- `tail_log.py` filters are optional; without `--pattern` it prints every new line (verbose). Use a short pattern and a small timeout.
- A successful example line we actually saw: `[ModLoader] [info] Mounting unpacked mod NecroSkillDemo v1.0.0`, followed by `[Debug] [info] "NecroSkillDemo: registered NecroSkillDemo_RingOfEmbers"`. A missing mount line means the mod was not enabled/loaded; a Lua traceback means scripts loaded and a line failed.

## Windows screenshot fallback (tool layer only)

`window.getScreenshot()` repeatedly returned `WINDOW_CHANGED` in the Aftertone run, and a relocated window left the menu off-screen. After one or two fresh observations, switch approach: use the accessibility `Transform.Move` / `Transform.Resize` actions to put the window on-screen (optionally smaller); capture the **DPI-aware** desktop (`SetProcessDPIAware()` then System.Drawing `CopyFromScreen` in PowerShell), crop to the window, and view at native size. Window-directed keys worked for menu navigation once the window was the right size. This is an environment workaround, not evidence of mod behavior; details are in [preflight.md](preflight.md) §7.
