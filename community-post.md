# CS2 on Linux: update-safe Wayland setup for stuck mouse movement (v1.2.0)

Follow-up for [Valve #4354](https://github.com/ValveSoftware/csgo-osx-linux/issues/4354)
and [the original report by u/Pretty_Library_2373](https://www.reddit.com/r/cs2/comments/1td29d6/mouse_bug_linux_native/).

On December 13, 2026, **v1.2.0** was validated on Ubuntu 26.10, GNOME 51
Wayland, Steam Snap rev 289 (`core26`) and AMD RADV. Both patched and
**unmodified stock** `SteamLinuxRuntime_sniper` passed two monitored
offline Dust II sessions (`2/2 PASS` each) with live Wayland socket
verification, mapped SDL hashing and free horizontal/vertical mouse
movement before and after Alt+Tab.

The [v1.2.0 setup](https://github.com/git-on-with-it/fix-cs2-wayland-linux)
leaves both `cs2.sh` and `SteamLinuxRuntime_sniper` untouched by default.
On Steam Snap, `./fix-cs2-wayland --apply` links the host Wayland socket
into `snap.steam` and enables a user service for login. You then set CS2
Launch Options manually to `SDL_VIDEO_DRIVER=wayland %command%` (reusing
any existing `%command%` and keeping game flags after it). `--legacy` and
`--patch-sniper` remain opt-in fallbacks.

If upgrading from v1.1.0, use Steam file verification to restore current
stock files and review old Snap resources rather than running the old
`--revert` over a Steam update.

Run `./fix-cs2-wayland --verify` while playing or `--test` for two
monitored 90-second Dust II rounds. Compatibility reports from NVIDIA, KDE
Plasma, Flatpak, native Steam and **PS5-Linux** setups are welcome via the
[compatibility form](https://github.com/git-on-with-it/fix-cs2-wayland-linux/issues/new?template=compatibility.yml).
