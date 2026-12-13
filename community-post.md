# CS2 on Linux: testing a Wayland workaround for stuck mouse movement

Follow-up for [Valve #4354](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354)
and [the original report by u/Pretty_Library_2373](https://www.reddit.com/r/cs2/comments/1td29d6/mouse_bug_linux_native/).

On December 12, 2026, two monitored sessions on Ubuntu 26.10, GNOME
Wayland and Steam Snap 289 had working mouse movement. Both used the
stock CS2 launcher, a Wayland override, a socket bridge **and patched
sniper**. That doesn't establish whether the bridge alone works. These
were baseline sessions, not tests of v1.2.0-rc.1 or measurements of lag.

The [candidate guide](https://github.com/git-on-with-it/fix-cs2-wayland-linux)
uses `./fix-cs2-wayland` for setup, including the Snap socket bridge.
Set CS2 Launch Options manually to `SDL_VIDEO_DRIVER=wayland %command%`
if empty. Reuse an existing `%command%` and keep flags after it. Editing
`cs2.sh` requires `--legacy`; the shared Snap runtime edit is a separate
`--patch-sniper` opt-in. Snap setup exits 2 when the runtime decision
is pending. To follow the December approach, close Steam and rerun setup
with that flag. Bridge-only remains experimental.

If upgrading from v1.1.0, use Steam verification for a current launcher
and review old Snap resources. Don't restore stale backups. `--revert`
undoes verified owned changes; remove only your own launch-option additions
manually.

If launch fails, check the socket and Snap link with `--status`. An `x11`
launcher default alone doesn't mean the override failed. Run `--verify`
while playing and check both mouse axes before and after Alt+Tab.
In `--test`, confirm each round (`1`, then `2`) only if both checks
worked and you intentionally quit normally; enter `no` after a crash.
DEB, Flatpak, Fedora and NVIDIA results are especially welcome. Please
review `--report` output before sharing and describe stutters separately
from mouse movement and average FPS.
