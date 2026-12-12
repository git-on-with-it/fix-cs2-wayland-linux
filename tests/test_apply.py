import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "fix-cs2-wayland"


class ApplyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.runtime = self.home / "run"
        self.runtime.mkdir()
        sock = socket.socket(socket.AF_UNIX)
        self.addCleanup(sock.close)
        sock.bind(str(self.runtime / "wayland-1"))
        self.steam = self.home / "snap/steam/common/.local/share/Steam"
        common = self.steam / "steamapps/common"
        self.launcher = common / "Counter-Strike Global Offensive/game/cs2.sh"
        self.entry = common / "SteamLinuxRuntime_sniper/_v2-entry-point"
        for path, text in [(self.launcher, "export SDL_VIDEO_DRIVER=x11\n"),
                           (self.entry, "#!/bin/sh\nset -eu\n")]:
            path.parent.mkdir(parents=True)
            path.write_text(text)
            path.chmod(0o751)
        for name, body in {
            "id": "echo 1000",
            "systemctl": 'echo "$@" >> "$HOME/calls"\n[ "$2" != "$FAIL" ]',
        }.items():
            stub = self.home / name
            stub.write_text("#!/bin/sh\n" + body + "\n")
            stub.chmod(0o700)

    def apply(self, *args, fail="", steam=""):
        return subprocess.run(
            ["bash", str(SCRIPT), *args], cwd=self.home, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=dict(HOME=str(self.home), PATH=f"{self.home}:{os.defpath}",
                     XDG_RUNTIME_DIR=str(self.runtime), WAYLAND_DISPLAY="wayland-1",
                     FAIL=fail, STEAM_DIR=str(steam)),
        )

    def test_default_preserves_stock_files_and_explains_manual_setup(self):
        before = [p.read_bytes() for p in (self.launcher, self.entry)]
        result = self.apply()
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("Snap setup incomplete", result.stdout)
        self.assertIn("decision needed", result.stdout)
        self.assertEqual(before, [p.read_bytes() for p in (self.launcher, self.entry)])
        self.assertTrue((self.runtime / "snap.steam/wayland-1").is_socket())
        for word in ("Pending", "Launch Options", "SDL_VIDEO_DRIVER=wayland %command%",
                     "Remove only", "--patch-sniper", "--verify"):
            self.assertIn(word, result.stdout)

    def test_default_recognizes_existing_bridge_not_just_a_marker(self):
        self.assertEqual(self.apply("--patch-sniper").returncode, 0)
        before = self.entry.read_bytes()
        self.assertEqual(self.apply().returncode, 0)
        self.assertEqual(self.entry.read_bytes(), before)
        self.entry.write_text("set -eu\n# WAYLAND_DISPLAY:-wayland-0\n")
        self.assertEqual(self.apply().returncode, 2)

    def test_mixed_installs_require_selection_and_isolate_revert(self):
        native = self.home / ".local/share/Steam"
        launcher = native / self.launcher.relative_to(self.steam)
        launcher.parent.mkdir(parents=True)
        launcher.write_bytes(self.launcher.read_bytes())
        result = self.apply("--legacy")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("STEAM_DIR", result.stdout)
        self.assertFalse((self.home / "calls").exists())
        result = self.apply("--legacy", steam=native)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("wayland", launcher.read_text())
        self.assertIn("x11", self.launcher.read_text())
        self.assertFalse((self.runtime / "snap.steam").exists())
        result = self.apply("--patch-sniper", steam=self.steam)
        self.assertEqual(result.returncode, 0, result.stdout)
        result = self.apply("--revert", steam=native)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("x11", launcher.read_text())
        self.assertIn("WAYLAND_DISPLAY", self.entry.read_text())
        self.assertTrue((self.runtime / "snap.steam/wayland-1").is_socket())

    def test_secondary_snap_library_rejects_ambiguous_runtime(self):
        extra = self.home / "Other Library"
        launcher = extra / self.launcher.relative_to(self.steam)
        launcher.parent.mkdir(parents=True)
        self.launcher.rename(launcher)
        (self.steam / "steamapps/libraryfolders.vdf").write_text(f'"path" "{extra}"\n')
        entry = extra / self.entry.relative_to(self.steam)
        entry.parent.mkdir(parents=True)
        entry.write_bytes(self.entry.read_bytes())
        result = self.apply("--patch-sniper")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse((self.home / "calls").exists())
        self.assertNotEqual(self.apply("--revert").returncode, 0)
        entry.unlink()
        result = self.apply("--patch-sniper")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("WAYLAND_DISPLAY", self.entry.read_text())
        self.assertIn("x11", launcher.read_text())

    def test_repair_blocks_mutations_even_with_force(self):
        manifest = self.steam / "steamapps/appmanifest_730.acf"
        manifest.write_text('"StateFlags" "131076"\n')
        result = self.apply("--legacy", "--patch-sniper", "--force")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("repair", result.stdout)
        self.assertFalse((self.home / "calls").exists())
        self.assertIn("x11", self.launcher.read_text())
        self.assertNotIn("WAYLAND_DISPLAY", self.entry.read_text())

    def test_configured_override_survives_launcher_reset_without_vdf_write(self):
        config = self.steam / "userdata/123/config/localconfig.vdf"
        config.parent.mkdir(parents=True)
        config.write_text('"apps" { "730" { "LaunchOptions" "SDL_VIDEO_DRIVER=wayland %command% -private" } }')
        before = config.stat().st_mtime_ns, config.read_bytes()
        self.assertEqual(self.apply("--legacy").returncode, 2)
        update = b"# Valve update\nexport SDL_VIDEO_DRIVER=x11\n"
        self.launcher.write_bytes(update)
        result = self.apply()
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("already configured", result.stdout)
        self.assertNotIn("Pending manual setup", result.stdout)
        self.assertNotIn("-private", result.stdout)
        self.assertEqual(before, (config.stat().st_mtime_ns, config.read_bytes()))
        self.assertEqual(self.launcher.read_bytes(), update)

    def test_v110_migration_never_restores_unverified_backup(self):
        backup = Path(f"{self.launcher}.backup-before-wayland-fix")
        backup.write_text("stale\n")
        self.launcher.write_text("export SDL_VIDEO_DRIVER=wayland\n")
        result = self.apply()
        self.assertIn("v1.1.0", result.stdout)
        self.assertIn("Verify integrity of game files", result.stdout)
        self.assertEqual(self.launcher.read_text(), "export SDL_VIDEO_DRIVER=wayland\n")
        self.assertEqual(backup.read_text(), "stale\n")

    def test_update_during_generation_is_not_adopted_as_original(self):
        stub = self.home / "sed"
        stub.write_text(f'''#!/bin/sh
/usr/bin/sed "$@"
if [ "$3" = "{self.launcher}" ]; then echo updated > "$3"; fi
''')
        stub.chmod(0o755)
        result = self.apply("--legacy")
        self.assertEqual(self.launcher.read_text(), "updated\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(Path(f"{self.launcher}.backup-before-wayland-fix").exists())

    def test_runtime_mode_change_during_generation_stops_install(self):
        stub = self.home / "awk"
        stub.write_text(f'''#!/bin/sh
/usr/bin/awk "$@"
if [ "$4" = "{self.entry}" ]; then chmod 700 "$4"; fi
''')
        stub.chmod(0o755)
        result = self.apply("--patch-sniper")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o700)
        self.assertNotIn("WAYLAND_DISPLAY", self.entry.read_text())

    def test_repair_started_after_preflight_blocks_replacement(self):
        stub = self.home / "cp"
        stub.write_text(f'''#!/bin/sh
/usr/bin/cp "$@"
mkdir -p "{self.steam}/steamapps/downloading/730"
''')
        stub.chmod(0o755)
        result = self.apply("--legacy")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("x11", self.launcher.read_text())

    def test_quoted_launcher(self):
        self.launcher.write_text('  export SDL_VIDEO_DRIVER="x11" # default\n')
        result = self.apply("--legacy")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(self.launcher.read_text(),
                         '  export SDL_VIDEO_DRIVER="wayland" # default\n')
        self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o751)

    def test_sniper_bridge_at_entry(self):
        stock = self.home / "stock"
        stock.write_bytes(self.entry.read_bytes())
        result = self.apply("--patch-sniper")
        self.assertEqual(result.returncode, 0, result.stdout)
        snap = self.runtime / "snap.steam"
        link = snap / "wayland-1"
        host = self.runtime / link.name

        def run(entry):
            subprocess.run(["sh", entry], cwd=snap, check=True,
                           env=dict(PATH=os.defpath, XDG_RUNTIME_DIR=str(snap),
                                    WAYLAND_DISPLAY=link.name))

        for entry in (stock, self.entry):
            run(entry)
            self.assertTrue(link.samefile(host))
        link.unlink()
        run(stock)
        self.assertFalse(os.path.lexists(link))
        run(self.entry)
        self.assertTrue(link.is_symlink() and link.samefile(host))

    def test_missing_runtime_anchor(self):
        original = b"#!/bin/sh\nset -e"
        self.entry.write_bytes(original)
        result = self.apply("--patch-sniper")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("OK:", result.stdout)
        self.assertIn(str(self.entry), result.stdout)
        self.assertEqual(self.entry.read_bytes(), original)

    def test_enable_failure_reports_session_only_and_retry(self):
        result = self.apply(fail="enable")
        self.assertIn("--user enable --now steam-snap-wayland.service",
                      (self.home / "calls").read_text())
        self.assertTrue((self.runtime / "snap.steam/wayland-1").is_socket())
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("OK:", result.stdout)
        self.assertIn("session-only", result.stdout)
        self.assertIn("retry", result.stdout)

    def test_reload_failure_stops_before_enable(self):
        result = self.apply(fail="daemon-reload")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("session-only", result.stdout)
        self.assertIn("daemon-reload", result.stdout)
        self.assertNotIn("--user enable", (self.home / "calls").read_text())

    def test_unknown_or_invalid_files_are_untouched(self):
        for path, text in [
            (self.launcher, "export SDL_VIDEO_DRIVER=x11,wayland\n"),
            (self.launcher, "export SDL_VIDEO_DRIVER=x11\nSDL_VIDEO_DRIVER=custom\n"),
            (self.launcher, "export SDL_VIDEO_DRIVER=x11\nif\n"),
            (self.entry, "set -eu\nif\n"),
            (self.entry, "set -eu\n# WAYLAND_DISPLAY:-wayland-0\n"),
        ]:
            with self.subTest(text=text):
                self.launcher.write_text("export SDL_VIDEO_DRIVER=x11\n")
                path.write_text(text)
                result = self.apply("--legacy" if path == self.launcher else "--patch-sniper")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("OK:", result.stdout)
                self.assertEqual(path.read_text(), text)

    def test_reapply_leaves_correct_scripts_in_place(self):
        result = self.apply("--legacy", "--patch-sniper")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("enabled for login", result.stdout)
        self.assertIn("set -eu\nif ", self.entry.read_text())
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o751)
        before = [p.stat() for p in (self.launcher, self.entry)]
        result = self.apply("--legacy", "--patch-sniper")
        self.assertEqual(result.returncode, 0, result.stdout)
        for path, old in zip((self.launcher, self.entry), before):
            self.assertEqual(path.stat().st_ino, old.st_ino)
            self.assertEqual(path.stat().st_mtime_ns, old.st_mtime_ns)
