# Changelog

## [v1.2.0](https://github.com/git-on-with-it/fix-cs2-wayland-linux/releases/tag/v1.2.0) — 2026-12-13

- Keep both `cs2.sh` and `SteamLinuxRuntime_sniper` unmodified by default:
  verified in a [monitored two-arm comparison](docs/sniper-comparison.md)
  that the Steam Snap Wayland socket bridge works with stock sniper (`2/2 PASS`).
- Fix a live `--test` false positive where Steam's `reaper` non-child
  `exit code -1` log entries were treated as crashes ([PR #18](https://github.com/git-on-with-it/fix-cs2-wayland-linux/pull/18)).
- Run Bash syntax, ShellCheck, 66 isolated tests and release packaging
  checks across Ubuntu 22.04 (Python 3.9) and Ubuntu 24.04 (Python 3.14).
- Automate tagged GitHub releases with `SHA256SUMS` and add issue forms,
  contributor guidance and private security reporting.

## [v1.2.0-rc.1](https://github.com/git-on-with-it/fix-cs2-wayland-linux/releases/tag/v1.2.0-rc.1) — 2026-12-13

- Prefer Steam Launch Options over editing the launcher. Make shared runtime edits optional.
- Verify live Wayland and SDL evidence and generate local diagnostic reports.
- Add a monitored two-round mouse test with countdown and explicit confirmation.
- Preserve newer Steam files on rollback and handle quoted X11 assignments
  in `--legacy` mode. [Details and regression tests](#known-issues-in-v110).

See [validation results](docs/validation.md).

## [v1.1.0](https://github.com/git-on-with-it/fix-cs2-wayland-linux/tree/v1.1.0)

- Earlier launcher-based workaround with Steam Snap socket setup and runtime patching.

### Known issues in v1.1.0

| Reproduced in v1.1.0 | Fixed in v1.2.0 (since v1.2.0-rc.1) |
|---|---|
| [Rollback after a Steam update](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/1): `--revert` could replace a newer launcher or sniper entry point with a stale backup. | Rollback checks ownership and file hashes. It preserves changed files and reports a conflict. [Rollback tests](https://github.com/git-on-with-it/fix-cs2-wayland-linux/blob/master/tests/test_rollback.py) |
| [False success](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/2): the patcher could leave `export SDL_VIDEO_DRIVER="x11"` unchanged while reporting success. | Default setup uses a manual Steam launch option. `--legacy` handles the quoted assignment and validates the edit. [Launcher tests](https://github.com/git-on-with-it/fix-cs2-wayland-linux/blob/master/tests/test_apply.py) |

Use the [migration instructions](README.md#migration-and-rollback) rather
than restoring an old backup. These fixes address the workaround itself.
They do not establish that Valve has fixed the underlying mouse issue.
