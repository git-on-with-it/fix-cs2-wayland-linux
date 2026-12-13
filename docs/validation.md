# v1.2.0 release notes and validation

**Released 2026-12-13.** Default setup guides a manual, per-game Wayland
override (`SDL_VIDEO_DRIVER=wayland %command%`) and leaves Valve's `cs2.sh`
and `SteamLinuxRuntime_sniper` unmodified. On Steam Snap, setup links the
host Wayland socket into `snap.steam` and enables a user service for login.
`--patch-sniper` and `--legacy` remain independent opt-in fallbacks. Rollback
verifies ownership and backup hashes before restoring files.
[Migration instructions](../README.md#migration-and-rollback) cover v1.1.0.

## Validation matrix

| Environment | Evidence | Result |
|---|---|---|
| Ubuntu 26.10, GNOME 51 Wayland, Steam Snap rev 289 (`core26`), AMD RADV | Live two-arm comparison on `52dd03a` ([details](sniper-comparison.md)) | **2/2 PASS** with patched sniper (100 s, 148 s) and **2/2 PASS** with stock sniper (150 s, 125 s) |
| Ubuntu 22.04 (Python 3.9) & Ubuntu 24.04 (Python 3.14) CI runners | GitHub Actions (`bash -n`, `shellcheck`, 66 isolated tests, release packaging) | **PASS** ([workflow runs](https://github.com/git-on-with-it/fix-cs2-wayland-linux/actions/workflows/test.yml)) |
| Steam DEB, Flatpak, KDE Plasma, NVIDIA | No direct validation by maintainer | Untested; [compatibility reports](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/new?template=compatibility.yml) welcome |
| Community observations (Fedora 44/45 GNOME Wayland, Ubuntu 26.04 PS5-Linux) | Player reports on [Valve #4354](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354) with earlier workaround | Community-reported, not direct v1.2.0 verification |

All live validation runs on 2026-12-13 used CS2 build **27215354**, sniper
**3.0.20261110.268881** (build **26572274**, runtime SDL **3.4.20** on disk)
and mapped CS2's bundled SDL **3.5.0-HEAD**
(`3e5ce8c0ec93e3b64f3041a3e4e7322988d88691bc1f544869670062ef230ad6`).
An earlier 2026-12-12 session froze when launched with exhausted swap; later
sessions after reboot and under `--test` memory monitoring completed normally.
About **80 FPS** was user-reported on integrated Radeon graphics, not a
frame-time or input-latency benchmark.

## Automated & isolated verification

- [x] `bash -n fix-cs2-wayland`, `shellcheck fix-cs2-wayland .github/package-release.sh`
  and `python3 -B -m unittest discover -s tests` (66 tests) pass across
  Python 3.9 and 3.14.
- [x] [Setup fixtures](../tests/test_apply.py): stock launcher and VDF
  remain untouched in default mode; active Steam repairs block edits; quoted
  `SDL_VIDEO_DRIVER="x11"` assignments are handled in `--legacy` mode.
- [x] [Rollback fixtures](../tests/test_rollback.py): simulated Valve
  updates, concurrent replacement changes, tampered backups and unverified
  v1.1.0 backups are preserved rather than overwritten.
- [x] [Mouse test fixtures](../tests/test_mouse.py): Steam Snap wrapper
  exit code `1` handoff, Steam `reaper` `exit code -1` non-child log entries,
  startup/in-game memory pressure aborts, countdown/notification gating and
  duplicate-vote flushing are covered.

## Completed release checklist

- [x] Verified Steam Snap handoff (`exit 1` wrapper followed by nonce-matched
  CS2 launch) and fixed `reaper` `exit code -1` log handling ([PR #18](https://github.com/git-on-with-it/fix-cs2-wayland-linux/pull/18)).
- [x] Completed [#5](sniper-comparison.md): stock sniper verified 2/2 PASS
  with `pressure-vessel` Wayland socket bind; shared runtime edit removed
  from default setup. Login link creation verified via `steam-snap-wayland.service`.
- [x] Completed two distinct ≥90 s monitored offline Dust II launches on the
  final stock-sniper configuration with live Wayland verification, mapped SDL
  hash check and manual mouse confirmation before and after Alt+Tab.
- [x] Linked sanitized evidence and green required CI checks before tagging `v1.2.0`.
