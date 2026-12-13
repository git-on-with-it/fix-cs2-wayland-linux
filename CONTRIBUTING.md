# Contributing

Start with a [bug, compatibility or feature report](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/new/choose).
For security problems, follow the [private reporting instructions](SECURITY.md).

## Test a change

Use a branch based on `master`. Keep the script standalone and run:

```sh
bash -n fix-cs2-wayland
shellcheck fix-cs2-wayland .github/package-release.sh
python3 -B -m unittest discover -s tests
```

Tests use temporary libraries and stubs. Never point automated tests at a
real Steam profile or desktop service. For a live [mouse test](README.md#mouse-test),
distinguish what the tool verified from what the player observed.

Open a pull request with the failing case, the fix and the test results.
The required check covers both Ubuntu/Python combinations.

## Publish a release (maintainers)

1. Review the [validation checklist](docs/validation.md). Keep incomplete
   live checks visible in prerelease notes. Complete them before a stable release.
2. Update `VERSION`, the README and [changelog](CHANGELOG.md) together.
   Merge the reviewed change into `master`.
3. Tag that commit with the exact version printed by `./fix-cs2-wayland --version`
   (`vX.Y.Z` or `vX.Y.Z-rc.N`). Push that tag only. Never move a published tag.
4. The tag workflow runs the tests, verifies the version and ancestry,
   then publishes `fix-cs2-wayland`, `LICENSE` and `SHA256SUMS` with generated
   notes. RC tags are marked as prereleases. Check the release and verify
   the three downloaded files together with `sha256sum --check SHA256SUMS`.
