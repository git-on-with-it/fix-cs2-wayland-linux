import hashlib
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "fix-cs2-wayland"


class Diagnostics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        # Substitute procfs only in the disposable script; production always reads /proc.
        source = SCRIPT.read_text().replace('Path("/proc")', 'Path("proc")')
        self.script = self.write("fix", source.replace('Path("/sys/class/drm")', 'Path("drm")'), 0o755)
        self.write("pgrep", "#!/bin/sh\necho 425\n", 0o755)
        self.write("ss", "#!/bin/sh\ncat sockets\n", 0o755)
        self.env = dict(HOME=tmp.name, XDG_RUNTIME_DIR=tmp.name, WAYLAND_DISPLAY="wayland-1",
                        PATH=f"{tmp.name}:/usr/bin:/bin", STEAM_DIR=tmp.name)
        self.write("id", "#!/bin/sh\necho 1000\n", 0o755)
        self.write("systemctl", """#!/bin/sh
case "$2" in
    is-enabled) echo enabled ;;
    is-active) echo inactive; exit 3 ;;
    *) touch "$HOME/unexpected"; exit 1 ;;
esac
""", 0o755)
        self.write(".config/systemd/user/steam-snap-wayland.service", "Type=oneshot")
        (self.home / "snap/steam").mkdir(parents=True)
        (self.home / "snap.steam").mkdir()
        (self.home / "snap.steam/wayland-1").symlink_to("../wayland-9")
        sock = socket.socket(socket.AF_UNIX)
        self.addCleanup(sock.close)
        sock.bind(str(self.home / "wayland-1"))
        self.game = self.home / "steamapps/common/Counter-Strike Global Offensive/game"
        self.write(self.game / "cs2.sh", 'export SDL_VIDEO_DRIVER="x11"\n')
        self.profile(123)

    def write(self, name, data, mode=0o644):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)
        path.chmod(mode)
        return path

    def profile(self, account):
        self.write(f"userdata/{account}/config/localconfig.vdf", """
"UserLocalConfigStore" { "Software" { "Valve" { "Steam" { "apps" {
    "731" { "LaunchOptions" "SDL_VIDEO_DRIVER=x11 %command%" }
    "730" { "LastPlayed" "10" "LaunchOptions" "SDL_VIDEO_DRIVER=wayland %command% -private" }
} } } } }
""")

    def cli(self, *args):
        def snapshot():
            return {p: p.lstat().st_mtime_ns for p in self.home.rglob("*")}
        before = snapshot()
        result = subprocess.run([self.script, *args], env=self.env, cwd=self.home, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(before, snapshot())
        self.assertNotIn("-private", result.stdout)
        return result

    def test_status_separates_default_override_link_and_login_persistence(self):
        result = self.cli("--status")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, "Wayland socket.*present")
        self.assertRegex(result.stdout, "Snap socket link.*../wayland-9.*broken")
        self.assertRegex(result.stdout, "Systemd service.*installed.*enabled")
        self.assertRegex(result.stdout, "Launcher default.*x11")
        self.assertRegex(result.stdout, "Steam override.*wayland")

    def test_ambiguous_profiles(self):
        self.profile(456)
        result = self.cli("--status")
        self.assertRegex(result.stdout, "Steam override.*unknown.*ambiguous")
        self.assertNotIn("userdata/", result.stdout)

    def running(self, runtime=False):
        self.write("steamapps/appmanifest_730.acf", '"buildid" "27215354"')
        binary = self.game / "bin/linuxsteamrt64"
        exe = self.write(binary / "cs2", "game", 0o755)
        self.write("proc/425/environ", "SDL_VIDEO_DRIVER=wayland\0PRIVATE=secret\0")
        (self.home / "proc/425/exe").symlink_to(exe)
        folder = self.home / "steamapps/common/SteamLinuxRuntime_sniper/sniper_platform_1/files/lib"
        lib = self.write((folder if runtime else binary) / "libSDL3.so.0", "3.5.0-HEAD")
        stat = lib.stat()
        dev = f"{os.major(stat.st_dev):02x}:{os.minor(stat.st_dev):02x}"
        self.write("proc/425/maps", f"100-200 r-xp 0 {dev} {stat.st_ino} {lib}\n")
        self.write("sockets", f"""u_str ESTAB 0 0 * 200 * 300 users:(("cs2",pid=425,fd=4))
u_str ESTAB 0 0 {self.home}/wayland-1 300 * 200 users:(("compositor",pid=5,fd=6))
""")
        return lib

    def test_live_bundled_sdl(self):
        lib = self.running()
        result = self.cli("--verify")
        self.assertEqual(result.returncode, 0, result.stdout)
        for field in ("PASS", "27215354", "wayland", "bundled", str(lib),
                      hashlib.sha256(b"3.5.0-HEAD").hexdigest()):
            self.assertIn(field, result.stdout)
        self.assertNotIn("secret", result.stdout)

    def test_live_sniper_sdl(self):
        self.running(runtime=True)
        result = self.cli("--verify")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Mapped SDL (runtime)", result.stdout)

    def test_report_only_exports_shareable_evidence(self):
        self.running()
        self.env.update(USER="private-name", HOSTNAME="private-host", XDG_SESSION_TYPE="wayland")
        self.profile(76561198012345678)
        self.write(self.game / "csgo/cfg/autoexec.cfg", "private-config")
        self.write("console.log", "private-log")
        result = self.cli("--report")
        self.assertEqual(result.returncode, 0, result.stdout)
        observed, manual = result.stdout.split("## User-reported")
        for value in ("## Observed", "27215354", "driver: wayland", "compositor: connected",
                      "SDL: bundled", hashlib.sha256(b"3.5.0-HEAD").hexdigest(),
                      "verified: yes", "Session: wayland"):
            self.assertIn(value, observed)
        for label in ("FPS", "Refresh rate", "VRR", "VSync", "Alt+Tab symptoms"):
            self.assertIn(f"{label}: unknown", manual)
        for private in (str(self.home), "private", "76561198012345678", "425", "secret", "PRIVATE"):
            self.assertNotIn(private, result.stdout)

    def test_report_matches_live_library_and_filters_device_data(self):
        del self.env["STEAM_DIR"]  # Discover both clients instead of selecting the fixture root.
        self.write("steam/steamapps/common/Counter-Strike Global Offensive/game/cs2.sh", "")
        root = self.home / "snap/steam/common/.local/share/Steam"
        self.game = root / "steamapps/common/Counter-Strike Global Offensive/game"
        self.write(self.game / "cs2.sh", "")
        self.running()
        self.write(root / "steamapps/appmanifest_730.acf", '"buildid" "27215354"')
        self.write("drm/card0/device/vendor", "0x1002\n")
        self.write("drm/card0/device/device", "0x73bf\n")
        self.write("drm/card1/device/vendor", "0x8086\n")
        self.write("drm/card1/device/device", "0x1234\nprivate-host")
        self.env["XDG_SESSION_TYPE"] = "wayland\nprivate-name"
        result = self.cli("--report")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Steam packaging: Snap", result.stdout)
        self.assertIn("GPU PCI IDs: 1002:73bf", result.stdout)
        self.assertIn("Session: unknown", result.stdout)
        self.assertNotIn("private", result.stdout)

    def test_offline_external_install_reports_only_unambiguous_metadata(self):
        self.write("pgrep", "#!/bin/sh\nexit 1\n", 0o755)
        del self.env["STEAM_DIR"]
        folders = f'"path" "{self.home}"'
        self.write(".var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/libraryfolders.vdf", folders)
        self.write("steamapps/appmanifest_730.acf", '"buildid" "123456"')
        output = self.cli("--report").stdout
        for field in ("Installed CS2 build: 123456", "Steam packaging: Flatpak",
                      "Live evidence", "Mapped SDL: unknown", "verified: no"):
            self.assertIn(field, output)
        self.write("steam/steamapps/libraryfolders.vdf", folders)
        output = self.cli("--report").stdout
        self.assertIn("Steam packaging: unknown", output)
        self.assertNotIn("123456", output)

    def test_report_without_game_does_not_infer_backend_or_packaging(self):
        self.write("pgrep", "#!/bin/sh\necho private-host >&2\nexit 1\n", 0o755)
        result = self.cli("--report")
        self.assertEqual(result.returncode, 0, result.stdout)
        for field in ("Requested SDL driver", "Wayland compositor", "Mapped SDL", "SDL SHA-256",
                      "Steam packaging", "GPU PCI IDs", "Session"):
            self.assertIn(f"{field}: unknown", result.stdout)
        self.assertIn("verified: no", result.stdout)
        self.assertNotIn("private-host", result.stdout)

    def test_read_only_actions_cannot_be_combined_with_mutation(self):
        for args in (("--apply", "--status"), ("--verify", "--revert"), ("--status", "--verify"),
                     ("--report", "--apply"), ("--revert", "--report")):
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("conflicting", result.stdout.lower())

    def assert_unverified(self):
        result = self.cli("--verify")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("NOT VERIFIED", result.stdout)
        self.assertNotIn("PASS", result.stdout)
        self.assertNotIn("secret", result.stdout)

    def test_absent_or_multiple_games(self):
        self.write("pgrep", "#!/bin/sh\nexit 1\n", 0o755)
        self.assert_unverified()
        self.running()
        self.write("pgrep", "#!/bin/sh\necho 425; echo 426\n", 0o755)
        self.assert_unverified()

    def test_inaccessible_proc(self):
        self.running()
        (self.home / "proc/425/environ").chmod(0)
        self.assert_unverified()

    def test_unrelated_client_or_mismatched_peer(self):
        self.running()
        sockets = (self.home / "sockets").read_text()
        for old, new in (("pid=425", "pid=4251"), ("300 * 200", "301 * 200"),
                         ("wayland-1", "wayland-10")):
            with self.subTest(old=old):
                self.write("sockets", sockets.replace(old, new))
                self.assert_unverified()

    def test_replaced_sdl_is_not_the_mapped_image(self):
        lib = self.running()
        self.write("replacement", "3.6.1").replace(lib)
        self.assert_unverified()

    def test_conflicting_driver(self):
        self.running()
        for value in ("x11", "wayland\0SDL_VIDEODRIVER=x11"):
            self.write("proc/425/environ", f"SDL_VIDEO_DRIVER={value}\0")
            self.assert_unverified()
