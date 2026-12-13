# Changelog

## Unreleased

- Check Bash syntax, ShellCheck and isolated tests across Ubuntu and Python versions.
- Automate tagged releases and publish checksums for the script and license.
- Add issue forms, contribution instructions and private security reporting.

## [v1.2.0-rc.1](https://github.com/git-on-with-it/fix-cs2-wayland-linux/releases/tag/v1.2.0-rc.1) — 2026-12-13

- Prefer Steam Launch Options over editing the launcher. Make shared runtime edits optional.
- Verify live Wayland and SDL evidence and generate local diagnostic reports.
- Add a monitored two-round mouse test with countdown and explicit confirmation.
- Preserve newer Steam files on rollback and handle quoted X11 assignments
  in `--legacy` mode. [Details and regression tests](#known-issues-in-v110).

See [validation results and outstanding checks](docs/validation.md).

## [v1.1.0](https://github.com/git-on-with-it/fix-cs2-wayland-linux/tree/v1.1.0)

- Earlier launcher-based workaround with Steam Snap socket setup and runtime patching.

### Known issues in v1.1.0

| Reproduced in v1.1.0 | Fixed in v1.2.0-rc.1 |
|---|---|
| [Rollback after a Steam update](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/1): `--revert` could replace a newer launcher or sniper entry point with a stale backup. | Rollback checks ownership and file hashes. It preserves changed files and reports a conflict. [Rollback tests](https://github.com/git-on-with-it/fix-cs2-wayland-linux/blob/v1.2.0-rc.1/tests/test_rollback.py) |
| [False success](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/2): the patcher could leave `export SDL_VIDEO_DRIVER="x11"` unchanged while reporting success. | Default setup uses a manual Steam launch option. `--legacy` handles the quoted assignment and validates the edit. [Launcher tests](https://github.com/git-on-with-it/fix-cs2-wayland-linux/blob/v1.2.0-rc.1/tests/test_apply.py) |

Use the [migration instructions](README.md#migration-and-rollback) rather
than restoring an old backup. These fixes address the workaround itself.
They do not establish that Valve has fixed the underlying mouse issue.
