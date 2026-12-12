# fix-cs2-wayland

**v1.2.0-rc.1** helps Linux players try native Wayland when the CS2 mouse
barely moves under XWayland. Default setup keeps Valve's launcher and shared
runtime intact. **You set the CS2 launch option yourself.**

Two December sessions worked on Ubuntu Steam Snap with **patched** sniper.
The bridge alone and the release candidate still need live validation.
See the [release notes and validation matrix](docs/validation.md).

## Set up from this checkout

Use your normal desktop account in a Wayland session. You need Bash, GNU
coreutils, awk, grep, sed, cmp and Python 3. Live checks use `pgrep`, `ss`
and access to `/proc`. Steam Snap setup also needs a systemd user manager.

1. Finish any Steam updates or repairs and exit CS2 and Steam. If upgrading,
   read [Migration and rollback](#migration-and-rollback) first.
2. From the repository directory, run:

   ```sh
   ./fix-cs2-wayland --version
   ./fix-cs2-wayland --status
   ./fix-cs2-wayland
   ```

   The last command is `--apply`. With multiple installations, prefix each
   command with `STEAM_DIR=/path/to/Steam` pointing to the **client root**
   that lists the intended library. Setup needs one CS2 installation.
   On Snap it links the session socket into `snap.steam` and attempts to
   enable `steam-snap-wayland.service` for login. **Exit 2 means Snap setup
   is incomplete:** there isn't one recognized patched sniper entry. To
   follow December's approach, review the shared edit below and run
   `./fix-cs2-wayland --patch-sniper` with Steam closed. Leaving sniper
   stock is an experimental choice pending the comparison.
3. Start Steam. Save your existing CS2 Launch Options. If empty, enter:

   ```text
   SDL_VIDEO_DRIVER=wayland %command%
   ```

   Keep game flags after `%command%`. For example, `-novid` becomes
   `SDL_VIDEO_DRIVER=wayland %command% -novid`. If `%command%` already
   exists, reuse it and put the assignment before it. Preserve wrappers;
   replace a conflicting driver assignment rather than adding a second one.
   The script does not write Steam profiles.
4. Launch CS2 normally. While it runs, use `./fix-cs2-wayland --verify`.
   Check the requested driver, compositor connection, build and mapped SDL
   source and SHA-256. A stock `x11` default in `--status` can coexist with
   a working override. Neither a menu label nor an SDL version proves the
   live backend or mouse behavior.

### Optional setup flags

- `--legacy` edits a recognized `game/cs2.sh` instead of guiding you through
  Launch Options. Steam updates can replace this edit.
- `--patch-sniper` adds a socket-link fallback to the **shared**
  `SteamLinuxRuntime_sniper/_v2-entry-point` for a selected Snap installation
  with one runtime. Other games can use that runtime. This is independent
  of `--legacy`; see the [open comparison](docs/sniper-comparison.md).
- `--force` skips the setup socket check. It cannot provide a compositor or
  bypass the Steam repair checks. See `./fix-cs2-wayland --help`.

## Migration and rollback

- **v1.1.0:** If the launcher was edited, use Steam's file verification
  for CS2 to obtain the current stock launcher. Wait for completion.
  Review old Snap services, links and runtime edits separately. A
  `.backup-before-wayland-fix` alone does not establish ownership or
  freshness. Never copy it over an update. Resolve conflicts before
  running default setup; keep a known working sniper setup while the
  comparison is open.
- **Undo manual options:** remove only `SDL_VIDEO_DRIVER=wayland` and
  `%command%` if you added them. Restore any value you replaced.
- **Undo script changes:** with Steam idle and closed, run
  `./fix-cs2-wayland --revert`. This also removes owned Snap resources.
  Restore requires an unchanged owned patch and verified backup. A conflict
  can leave a partial rollback: inspect each message and `--status`, keep
   changed files, and use Steam verification for current stock files.
   Patching and restoring require Linux `renameat2` exchange support on
   the library filesystem. Keep any `.exchange-*` files for inspection:
   they may contain a concurrent update. The tool checks Steam activity,
   hashes and modes, but cannot lock out Steam or other writers.
  To switch from a verified legacy edit, revert first, then repeat default
  setup, including any needed Snap fallback.

## If it doesn't work

- **No launch:** check `--status` for a host socket and, on Snap, a
  connected link. A session-only bridge can work even if enable failed.
  Check `systemctl --user status steam-snap-wayland.service`, resolve the
  error and retry setup. A oneshot can be inactive after success. Check
  login enablement and the link again after a fresh login, before Steam.
- **Unknown override or verification:** check the intended Steam profile
  yourself. Run `--verify` with one accessible CS2 process. Missing evidence
  is not a pass. After an update, recheck the build and mapped SDL.
- **Mouse still sticks:** test horizontal and vertical motion before and
  after Alt+Tab. For a monitored pair, leave Steam open, exit CS2 and run
  `./fix-cs2-wayland --test` in a terminal (Python 3.9+ with Linux pidfd
   support). It needs a recognized Steam client root (native, Snap or
   Flatpak) with a single owner for the selected game library. It requests
   two offline Dust II starts with temporary
  `-insecure +map de_dust2` arguments. Never save those in Launch Options.
  **Keep playing until READY.** Each identified CS2 session starts its own
  `01:30` countdown. It updates one terminal line on stderr, so
  `./fix-cs2-wayland --test | tee mouse.log` records milestones without
  every tick. At 90 seconds the script checks Wayland live. Only success
  prints READY and requests a critical desktop notification via `notify-send`
  if available. If you see no notification, check the terminal.
  Once READY and done testing, quit with Alt+F4 and **wait for the prompt**.
  Enter `1` or `yes 1` for the first
   round and `2` or `yes 2` for the second **only** after a normal,
   intentional quit and free movement on both axes before and after Alt+Tab.
   Typos repeat the prompt; `no` or EOF stops the pair. Steam usually owns
   the game's exit status. The test rejects known abnormal exits and scans
   new client console and game-process log lines for failure signs. Logs
   can be incomplete, delayed or ambiguous; never confirm a crash or abort.
   Memory checks run from launch request through exit, including startup.
   If aborted before discovery, Steam may still start the game.
  The test reserves 3 GiB available memory and 25% of swap free (capped
  at 1 GiB; none on swapless hosts). These are abort thresholds, not game
  requirements. On abort check that CS2 closed; restart the pair after
  resolving the problem.

## Community reports

[Valve issue #4354](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354)
and [SDL issue #16163](https://github.com/libsdl-org/SDL/issues/16163)
provide background. The following demonstration is from
[u/Pretty_Library_2373's report](https://www.reddit.com/r/cs2/comments/1td29d6/mouse_bug_linux_native/),
not a candidate test. [Full clip](docs/media/mouse-bug-linux-native.mp4)
and [original post](docs/media/original-post-screenshot.png). Available for
removal on the author's request.

![CS2 mouse stuck near the center](docs/media/mouse-bug-stuck.gif)

DEB, Flatpak, Fedora and NVIDIA results are welcome, including failures.
Use `./fix-cs2-wayland --report` while playing and review the
[local report](docs/report.md) before sharing. Avoid raw logs and paths.

MIT. See [LICENSE](LICENSE).
