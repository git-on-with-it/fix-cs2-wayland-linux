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
        steam = self.home / "snap/steam/common/.local/share/Steam"
        common = steam / "steamapps/common"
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

    def apply(self, fail=""):
        return subprocess.run(
            ["bash", str(SCRIPT), "--apply"], cwd=self.home, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=dict(HOME=str(self.home), PATH=f"{self.home}:{os.defpath}",
                     XDG_RUNTIME_DIR=str(self.runtime), WAYLAND_DISPLAY="wayland-1",
                     FAIL=fail),
        )

    def test_quoted_launcher(self):
        self.launcher.write_text('  export SDL_VIDEO_DRIVER="x11" # default\n')
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.launcher.read_text(),
                         '  export SDL_VIDEO_DRIVER="wayland" # default\n')
        self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o751)

    def test_missing_runtime_anchor(self):
        original = b"#!/bin/sh\nset -e"
        self.entry.write_bytes(original)
        result = self.apply()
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
                result = self.apply()
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertNotIn("OK:", result.stdout)
                self.assertEqual(path.read_text(), text)

    def test_reapply_leaves_correct_scripts_in_place(self):
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("enabled for login", result.stdout)
        self.assertIn("set -eu\nif ", self.entry.read_text())
        self.assertEqual(self.entry.stat().st_mode & 0o777, 0o751)
        before = [p.stat() for p in (self.launcher, self.entry)]
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stdout)
        for path, old in zip((self.launcher, self.entry), before):
            self.assertEqual(path.stat().st_ino, old.st_ino)
            self.assertEqual(path.stat().st_mtime_ns, old.st_mtime_ns)
