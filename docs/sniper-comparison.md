# Does Steam Snap need the sniper patch? (#5)

**Open — live comparison pending.** Keep the known-working patched setup and
the explicit Snap-only `--patch-sniper` fallback. The December sessions did
not isolate the patch. Neither fixtures nor those sessions count as candidate
launches.

| Evidence | Entry point | Bridge at start | Result |
|---|---|---|---|
| Isolated socket | Stock | Present / absent | Resolves to host socket / stays absent |
| Isolated socket | December patch and candidate patch | Present / absent | Resolves to host socket / creates link to host socket |
| 2026-12-12 baseline | December patch | Service + link | Two monitored, manually confirmed sessions |
| Pre-review A (`d29dced`) | December patch | Link created at login before Steam | 1 attempted, 106 s, verified; confirmation input rejected |
| Final candidate A | Patched | Fresh login required | 0/2 attempted |
| Final candidate B | Stock | Fresh login required | 0/2 attempted |

On 2026-12-12, the service completed and the socket link was created at
19:06:45, before Steam started at 19:10:57. The pre-review test ran from
20:03:45 to 20:05:31 on the reference build below. The Snap wrapper returned
1, but the nonce-matched game started, was monitored through exit and verified
native Wayland with the bundled SDL hash below. The player reported normal
movement after Alt+Tab. The terminal rejected `1` instead of `yes 1` and
stopped before the second launch. This is diagnostic evidence, not a pass.

Reproduce the candidate fixture from the repository root:
`python3 -B -m unittest discover -s tests -k sniper_bridge_at_entry`.
It runs minimal entry scripts against a temporary Unix socket with a stub
service manager. Separately, running only the verified scripts' prologues
through `set -eu` and any bridge block in the same isolated layout gave
the same results. December used `ln -sfn`; the candidate uses `ln -sT`.
This checks link creation, not Snap confinement or compositor access.

## Read-only reference (2026-12-12)

Ubuntu 26.10, GNOME Wayland, Steam Snap 289, CS2 27215354, stock `cs2.sh`,
sniper 3.0.20261110.268881 (build 26572274). Both app manifests reported
`StateFlags=4`.

| File | Fingerprint |
|---|---|
| Stock launcher | SHA-256 `fe80e7a2f214d5cfb03e35070731cfb1e4eb8c3c238c419a1aae45be4529e971` |
| Bundled SDL on disk (not proof of mapping) | SHA-256 `3e5ce8c0ec93e3b64f3041a3e4e7322988d88691bc1f544869670062ef230ad6` |
| Stock `_v2-entry-point` | 9257 bytes, SHA-1 `2ae36059bd21eaaa5501431b1933e808ec7699d3` |
| Installed December entry | SHA-1 `192183c757d7358e55e3c5c64ad75093c4808bec` |

`appmanifest_1628350.acf` selected depot 1628351, manifest
2942132435763401398. In `depotcache/1628351_2942132435763401398.manifest`,
the `_v2-entry-point` file record's size and content SHA-1 matched the
backup. `diff -u` against the installed entry showed only three bridge
lines after `set -eu`. Recheck against the **currently installed** depot
each time; neither a backup name nor this table authorizes a restore.

## Operator protocol

1. Select one Snap library and one candidate revision. With Steam fully
   exited, no runtime users and no pending update or repair, repeat the
   manifest and diff checks above. Stop on ambiguity or mismatch. Keep
   private, permission-preserving copies of the verified stock and working
   patched entries outside Steam; verify both hashes. Record the revision,
   session, builds, Snap revision, launcher and entry hashes for each arm.
2. Start A with the working patch. Keep the stock launcher,
   `SDL_VIDEO_DRIVER=wayland %command%`, enabled socket service and other
   settings identical. For **each** arm, manually start a fresh login
   session. Before opening Steam, use `./fix-cs2-wayland --status` to check
   that the service recreated the link to the current session socket.
   Do not repair it by hand. Recheck versions and entry after Steam starts.
3. Run `./fix-cs2-wayland --test` (#6) once per arm. Require two distinct
   offline Dust II launches, monitored through exit, each ≥90 seconds with
   live native Wayland verification and free horizontal and vertical mouse
   motion before and after Alt+Tab. Confirm each separately. Record run
   number, duration, mapped SDL source and SHA-256, backend, mouse verdict,
   login check and any failure category. Omit paths, identifiers and logs.
4. Only after A passes, exit Steam and repeat the idle and hash guards.
   For B, change **only** the selected `_v2-entry-point`: stage the verified
   stock copy beside it, preserve mode, verify the staged hash and recheck
   the destination against A before atomic replacement. Repeat steps 2–3.
   Do not use a blanket revert or touch another library.
5. On failure, abort or missing evidence, stop the sequence and record why.
   After Steam exits, restore the saved working entry with the same guards
   only if the installed build is unchanged and the destination still
   matches the trial hash. Verify the restored hash and bridge. Never
   overwrite drift; re-establish a verified working setup first. Any build,
   revision or mapped SDL change invalidates both arms; restart at A.

If both arms pass, keep shared edits out of default setup for that tested
combination. If only A passes and B fails reproducibly under identical
conditions, document the failure and retain the explicit fallback. Otherwise
leave the question open.
