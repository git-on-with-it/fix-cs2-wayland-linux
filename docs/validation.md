# v1.2.0-rc.1 release notes and validation

**Release pending.** Default setup now guides a manual, per-game Wayland
override instead of editing `cs2.sh`. Snap setup includes the socket bridge;
`--patch-sniper` and `--legacy` are independent opt-ins. Rollback checks
ownership and backup integrity. [Migration instructions](../README.md#migration-and-rollback)
cover older installations. Live verification, a two-launch mouse test and
[local reports](report.md) separate backend evidence from player observations.

## What has been tested?

| Environment | Evidence | Result |
|---|---|---|
| Ubuntu 26.10, GNOME Wayland, Steam Snap rev 289 | Direct historical baseline, 2026-12-12 | Two successful monitored sessions with manual mouse confirmation |
| Steam Snap, patched vs stock sniper | [Comparison protocol and fingerprints](sniper-comparison.md) | Live decision pending; bridge alone unconfirmed |
| Final candidate on Steam Snap | Live validation | 0/2 confirmed here; login persistence pending |
| Steam DEB, Flatpak, Fedora, NVIDIA | No direct validation for these combinations | Untested; reports welcome |
| [Community reports](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354) | Player observations on other setups | Not direct verification |

The baseline used CS2 build **27215354**, sniper **3.0.20261110.268881**,
runtime SDL **3.4.20** and bundled SDL **3.5.0-HEAD**. Versions on disk
do not establish which library was mapped. Both starts used stock `cs2.sh`,
`SDL_VIDEO_DRIVER=wayland %command%`, the v1.1.0 socket bridge and patched
sniper. An earlier session froze under memory pressure; the cause is unknown.
The two successful sessions followed a reboot. About **80 FPS** was
user-reported, not a latency or frame-pacing benchmark.

## Isolated evidence, 2026-12-12

Local checks on `5f798eb` and again after merging integration at `efc313a`.
Temporary libraries and a stub user service manager, no live Steam or game.

- [x] `bash -n fix-cs2-wayland` and `python3 -B -m unittest discover -s tests`
  passed (45 tests before merge, 51 after). `--version` and `--help`
  identify v1.2.0-rc.1. The merged [launch fixtures](../tests/test_mouse.py)
  cover Steam Snap exit 1 during handoff. The [pre-review run](sniper-comparison.md)
  verified that handoff, but did not complete the confirmation pair.
  [CI for `56fdf2c`](https://github.com/git-on-with-it/fix-cs2-wayland-linux/actions/runs/49013994897)
  passed; this is not final-candidate evidence.
- [x] [Setup fixtures](../tests/test_apply.py): a simulated launcher reset
  survived default setup; existing options and VDF modification time stayed
  intact. An active repair blocked writes.
- [x] [Rollback fixtures](../tests/test_rollback.py): replacing both patched
  files with simulated updates caused a conflict and preserved both updates.
  Repeated revert preserved original contents and permissions.
- [x] Additional CLI check using the temporary `ApplyTests` setup: twice ran
  `--legacy --patch-sniper` then `--revert` on the same fixture. All four
  commands succeeded. The link appeared and was removed each cycle; both
  files returned to their original bytes and modes after each revert.

## Final candidate checklist

- [ ] Record the exact final commit and builds. Verify the #6 Steam Snap
  handoff case (exit 1 despite a valid launch); a wrapper exit alone is
  not a game verdict. Repeat the isolated checks above on the final revision.
- [ ] Complete [#5](sniper-comparison.md) and record the runtime decision.
  After a fresh login, before starting Steam, confirm `--status` shows
  login enabled and a recreated link to the current session socket.
- [ ] Run `--test` on the final configuration. Record **two distinct**
  offline Dust II starts with identical mode, build and mapped SDL hash.
  For each, record duration ≥90 s, live Wayland verification, SDL source
  and hash, monitoring through exit, and manual confirmation on both axes
  before and after Alt+Tab. On failure stop, record the result, restore
  known-good state safely and restart the pair after changing one variable.
- [ ] Attach sanitized results and the exact green
  [CI run](https://github.com/git-on-with-it/fix-cs2-wayland-linux/actions/workflows/test.yml)
  for that commit. Check all P0/P1 criteria before release.
