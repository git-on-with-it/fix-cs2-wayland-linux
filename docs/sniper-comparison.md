# Does Steam Snap need the sniper patch? (#5)

**Resolved — no.** On Steam Snap rev 289 (`core26`), stock
`SteamLinuxRuntime_sniper` passed both monitored Dust II sessions once the
Wayland socket link was present in `snap.steam`. Default setup in **v1.2.0**
therefore keeps both `cs2.sh` and `_v2-entry-point` unmodified, installing
only the socket link and login user service on Snap. `--patch-sniper`
remains an explicit opt-in fallback if the user service cannot run before Steam.

| Evidence | Entry point | Bridge at start | Result |
|---|---|---|---|
| Isolated socket | Stock | Present / absent | Resolves to host socket / stays absent |
| Isolated socket | December patch and candidate patch | Present / absent | Resolves to host socket / creates link to host socket |
| 2026-12-12 baseline | December patch | Service + link | Two monitored, manually confirmed sessions |
| Pre-review A (`d29dced`) | December patch | Link created at login before Steam | 1 attempted, 106 s, verified; prompt rejected `1` before fix |
| Final candidate A (`52dd03a`) | Patched (`192183c7…`) | Service + link | **2/2 PASS** (100 s, 148 s), native Wayland + bundled SDL verified |
| Final candidate B (`52dd03a`) | Stock (`2ae36059…`) | Link removed, recreated by `steam-snap-wayland.service` before fresh Steam start | **2/2 PASS** (150 s, 125 s), native Wayland + bundled SDL + `pressure-vessel` bind verified |

Login creation of the socket link by `steam-snap-wayland.service` was
verified on the current boot (`2026-12-12 19:06:45`, prior to Steam starting
at `19:10:57`). Before Arm B on `2026-12-13`, Steam and all runtime helpers
were exited, the socket link was removed and recreated solely via
`systemctl --user start steam-snap-wayland.service`, and Steam was started
fresh. In Arm B, `SteamLinuxRuntime_sniper/var/slr-latest.log` confirmed
`pressure-vessel-wrap` bound the socket into the container without any
entry-point modification:

```text
pressure-vessel-wrap: I: Allowing wayland access
pressure-vessel-wrap: D: --ro-bind /run/user/<uid>/snap.steam/wayland-0 /run/pressure-vessel/wayland-0
pressure-vessel-wrap: D: --symlink ../../pressure-vessel/wayland-0 /run/user/<uid>/wayland-0
```

Reproduce the isolated fixture from the repository root:
`python3 -B -m unittest discover -s tests -k sniper_bridge_at_entry`.

## Verified environment (2026-12-12 / 2026-12-13)

Ubuntu 26.10, GNOME Shell 51.0 (Wayland), Steam Snap rev 289 (`1.0.0.87`,
`core26`), CS2 build `27215354`, stock `cs2.sh`, sniper
`3.0.20261110.268881` (build `26572274`), AMD RADV (`1002:150e`). Both app
manifests reported `StateFlags=4`. `snap run steam.test` reported
`GLX passed` and `Vulkan passed`.

| File | Fingerprint |
|---|---|
| Stock launcher (`cs2.sh`) | SHA-256 `fe80e7a2f214d5cfb03e35070731cfb1e4eb8c3c238c419a1aae45be4529e971` |
| Mapped bundled SDL (`libSDL3.so.0`) | SHA-256 `3e5ce8c0ec93e3b64f3041a3e4e7322988d88691bc1f544869670062ef230ad6` |
| Stock `_v2-entry-point` (depot 1628351 manifest `2942132435763401398`) | 9257 bytes, SHA-1 `2ae36059bd21eaaa5501431b1933e808ec7699d3` |
| Patched `_v2-entry-point` (Arm A) | 9523 bytes, SHA-1 `192183c757d7358e55e3c5c64ad75093c4808bec` |

All four final-candidate sessions across Arms A and B verified live native
Wayland compositor connectivity, mapped the bundled `3.5.0-HEAD` SDL binary
above, stayed above memory reserve thresholds from launch through exit, and
had manual confirmation of normal intentional exit plus free horizontal and
vertical mouse movement before and after Alt+Tab.
