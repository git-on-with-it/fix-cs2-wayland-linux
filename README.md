# fix-cs2-wayland

[![Tests](https://github.com/git-on-with-it/fix-cs2-wayland-linux/actions/workflows/test.yml/badge.svg?branch=master)](https://github.com/git-on-with-it/fix-cs2-wayland-linux/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/git-on-with-it/fix-cs2-wayland-linux?include_prereleases)](https://github.com/git-on-with-it/fix-cs2-wayland-linux/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

If you can barely turn your camera in Counter-Strike 2 on Linux, try running
CS2 directly on Wayland instead of XWayland. This tool checks your setup,
helps Steam Snap reach the Wayland socket and verifies the running game.

**v1.2.0** · [Setup](#setup) · [Mouse test](#mouse-test) · [Troubleshooting](#troubleshooting) · [Rollback](#migration-and-rollback)

**Using v1.1.0?** After a Steam update, avoid running the old `--revert`:
it can overwrite newer files. The old patcher could also report success
while leaving X11 selected. [Both fixes are in v1.2.0](CHANGELOG.md#known-issues-in-v110).
Read [Migration and rollback](#migration-and-rollback) before upgrading.

## Setup

Use your regular desktop account in a Wayland session. Run the commands
below from the repository directory, without `sudo`.

### 1. Check your installation

Let Steam finish any updates or repairs, then close CS2 and Steam.

```sh
./fix-cs2-wayland --status
./fix-cs2-wayland --apply
```

By default, the script leaves `cs2.sh`, the shared Steam runtime and your
Steam profile untouched. **You set the launch option in step 2.**

**Steam Snap only:** Setup links the Wayland socket into `snap.steam` and
enables `steam-snap-wayland.service` to recreate the link at login. Both
`cs2.sh` and `SteamLinuxRuntime_sniper` stay untouched ([comparison results](docs/sniper-comparison.md)).
If your system cannot run user systemd services before Steam starts,
`./fix-cs2-wayland --patch-sniper` remains available as an optional fallback.

### 2. Set the CS2 launch option

Open Steam and save a copy of your current CS2 **Launch Options**. If the
field is empty, paste:

```text
SDL_VIDEO_DRIVER=wayland %command%
```

Already have options? Keep your game flags after `%command%`. For example,
`-novid` becomes `SDL_VIDEO_DRIVER=wayland %command% -novid`. If you already
use a wrapper, keep it and reuse the existing `%command%`. Replace any
conflicting driver setting.

### 3. Verify Wayland

Start CS2 normally. With the game running, open a terminal and run:

```sh
./fix-cs2-wayland --verify
```

Look for `PASS: live CS2 Wayland connection verified`. The launcher may
still show `x11` in `--status`: that is its default, not the live driver.
The next step checks whether the mouse actually works.

## Mouse test

Close CS2, **leave Steam open** and run:

```sh
./fix-cs2-wayland --test
```

The test starts two offline Dust II sessions. Repeat these steps in each:

1. Move the camera left, right, up and down. Switch away with **Alt+Tab**,
   return to CS2 and try again.
2. **Wait for `READY` before closing CS2.** The terminal counts down from
   `01:30`. After 90 seconds, the tool checks Wayland and sends a desktop
   notification if available. If you see no notification, check the terminal.
3. Once you see `READY` and have tested the mouse, close CS2 with **Alt+F4**.
4. **Wait for the terminal prompt.** If you quit normally and movement worked
   before and after Alt+Tab, type `1` for the first round or `2` for the
   second, then press **Enter**. Type `no` if anything went wrong.

Closing early ends the test before the prompt appears. A typo repeats the
question. Both rounds must pass on the same setup.

<details>
<summary>What the test checks and records</summary>

- The timer starts when the tool identifies the game process. `READY`
  means the live Wayland check passed. It does not confirm mouse movement.
- The test uses `-insecure +map de_dust2` for these launches only. Never
  save those flags in Steam Launch Options.
- Memory monitoring runs from launch through exit. The test stops below
  3 GiB available RAM or 25% free swap (capped at 1 GiB; skipped without
  swap). These are test limits, not CS2 requirements. If startup was
  interrupted, check whether Steam started the game anyway.
- Steam may not expose the game's exit status. The tool checks new Steam
  log entries for failures, but never confirm a crash as a normal exit.
- To save milestones without every countdown tick, run
  `./fix-cs2-wayland --test | tee mouse.log`. Keep raw logs private.

</details>

## Troubleshooting

| Symptom | What to check |
|---|---|
| CS2 does not start | Run `--status`. Check the host Wayland socket and, on Snap, the socket link. |
| The Snap link disappears after login | Run `systemctl --user status steam-snap-wayland.service`. A completed oneshot can show `inactive`. Check the link before opening Steam. |
| `--verify` cannot confirm Wayland | Run exactly one CS2 instance. Check the active Steam profile and whether `pgrep`, `ss` and `/proc` are accessible. |
| The mouse still sticks | Run `--report` while CS2 is open. Review the [local report](docs/report.md) before sharing it with a description of what happened. |

<details>
<summary>Requirements, multiple installations and advanced options</summary>

- Setup uses Bash, GNU coreutils, awk, grep, sed, cmp and Python 3.
  Steam Snap uses the systemd user manager. `--test` needs an interactive
  terminal, Python 3.9+ with Linux pidfd support and one recognized Steam
  client for the game library. Desktop notifications use `notify-send`.
- With multiple installations, prefix each command with
  `STEAM_DIR=/path/to/Steam`. Select the **client root** that lists the
  library, not the game directory.
- `--legacy` edits `game/cs2.sh` instead of using Launch Options. Steam
  updates may undo it. It is independent of `--patch-sniper`.
- `--force` skips the setup socket check. It cannot supply a missing
  compositor or bypass repair checks. See `./fix-cs2-wayland --help`.

</details>

## Migration and rollback

**Upgrading from v1.1.0:** If you edited `cs2.sh` or `SteamLinuxRuntime_sniper`,
use Steam's file verification to restore the current stock files, review old
Snap links/services, and run default setup. Never copy an old
`.backup-before-wayland-fix` over a newer Steam file. See
[validation results](docs/validation.md) for tested systems and open
[compatibility reports](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/new?template=compatibility.yml)
(including NVIDIA, KDE Plasma, Flatpak, native Steam and PS5-Linux).

**Undo this setup:** Restore the CS2 Launch Options you saved in step 2.
Then close CS2 and Steam and run:

```sh
./fix-cs2-wayland --revert
```

This removes tool-owned Snap resources and restores verified backups only
when the patched files are unchanged. It does not edit your Launch Options.
If rollback reports a conflict, check `--status` and use Steam verification
for current stock files. Keep any `.exchange-*` files for inspection:
they may contain a concurrent update. Patching and restoring require
filesystem support for Linux `renameat2` exchange.

## Background

[Valve issue #4354](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354) ·
[SDL issue #16163](https://github.com/libsdl-org/SDL/issues/16163) ·
[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

<details>
<summary>See the original mouse problem</summary>

![CS2 camera movement restricted near the center](docs/media/mouse-bug-stuck.gif)

[Full clip](docs/media/mouse-bug-linux-native.mp4) and
[screenshot](docs/media/original-post-screenshot.png) from
[u/Pretty_Library_2373's report](https://www.reddit.com/r/cs2/comments/1td29d6/mouse_bug_linux_native/).
Available for removal at the author's request.

</details>
