import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "fix-cs2-wayland"


class Rollback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        common = self.home / "snap/steam/common/.local/share/Steam/steamapps/common"
        self.launcher = common / "Counter-Strike Global Offensive/game/cs2.sh"
        self.runtime = common / "SteamLinuxRuntime_sniper/_v2-entry-point"
        for path in (self.launcher, self.runtime):
            path.parent.mkdir(parents=True)
            path.write_text("#!/bin/sh\nset -eu\nexport SDL_VIDEO_DRIVER=x11\n")
            path.chmod(0o751)
        self.env = dict(HOME=tmp.name, XDG_RUNTIME_DIR=tmp.name,
                        PATH=f"{tmp.name}:/usr/bin:/bin")
        self.service = self.home / ".config/systemd/user/steam-snap-wayland.service"
        self.link = self.home / "snap.steam/wayland-0"
        self.service.parent.mkdir(parents=True)
        self.link.parent.mkdir()
        for name, body in (("id", "echo 1000"), ("systemctl", 'echo "$@" >> "$HOME/calls"')):
            stub = self.home / name
            stub.write_text("#!/bin/sh\n" + body + "\n")
            stub.chmod(0o755)

    def shell(self, action, success=True, race=False):
        functions, dispatch, _ = SCRIPT.read_text().partition('\ncase "$ACTION" in')
        if race:
            functions = functions.replace('    exchange(stage, target)',
                                          '    target.write_text("update\\n")\n    exchange(stage, target)', 1)
        self.assertTrue(dispatch, "expected to load functions without running the CLI")
        result = subprocess.run(["bash"], input=functions + "\n" + action,
                                cwd=self.home, env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stderr

    def install(self):
        self.shell('''
for f in "${CS2_SCRIPTS[@]}" "${SLR_ENTRIES[@]}"; do
    echo wayland > "$f.new"
    install_owned_file "$f" "$f.new" "$(source_pin "$f")"
done
''')

    def test_valve_update_survives_revert(self):
        self.install()
        for path in (self.launcher, self.runtime):
            self.assertIn("wayland", path.read_text())
            path.write_text("Valve update\n")
        errors = self.shell("revert_all", success=False)
        for path in (self.launcher, self.runtime):
            self.assertEqual(path.read_text(), "Valve update\n")
            self.assertIn(str(path), errors)

    def test_repeated_install_and_revert_preserve_contents_and_mode(self):
        original = self.launcher.read_bytes()
        self.install()
        self.install()
        for path in (self.launcher, self.runtime):
            self.assertEqual(path.stat().st_mode & 0o777, 0o751)
        self.shell("revert_all")
        self.shell("revert_all")
        for path in (self.launcher, self.runtime):
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(path.stat().st_mode & 0o777, 0o751)

    install_service = 'echo unit > "$SERVICE_PATH.new"\ninstall_owned_file "$SERVICE_PATH" "$SERVICE_PATH.new"'
    install_link = 'ensure_owned_link "$SNAP_RUNTIME_DIR/wayland-0" ../wayland-0'

    def test_unrelated_resources_are_never_claimed(self):
        self.service.write_text("unit\n")
        self.link.symlink_to("../other")
        self.shell(self.install_service, success=False)
        self.shell(self.install_link, success=False)
        self.shell("revert_all")
        self.assertEqual(self.service.read_text(), "unit\n")
        self.assertEqual(os.readlink(self.link), "../other")
        self.assertFalse((self.home / "calls").exists())

    def test_only_owned_service_and_link_removed_once(self):
        for _ in range(2):
            self.shell(self.install_service)
            self.shell(self.install_link)
        self.assertEqual(self.service.read_text(), "unit\n")
        self.assertEqual(os.readlink(self.link), "../wayland-0")
        self.shell("revert_all")
        self.shell("revert_all")
        self.assertFalse(self.service.exists())
        self.assertFalse(self.link.is_symlink())
        self.assertEqual((self.home / "calls").read_text().splitlines(), [
            "--user disable steam-snap-wayland.service", "--user daemon-reload"])

    def test_changed_service_and_recreated_link_survive(self):
        self.shell(self.install_service)
        self.shell(self.install_link)
        self.service.write_text("custom\n")
        other = self.home / "other"
        other.symlink_to("../wayland-0")
        other.replace(self.link)
        self.shell("revert_all", success=False)
        self.assertEqual(self.service.read_text(), "custom\n")
        self.assertEqual(os.readlink(self.link), "../wayland-0")
        self.assertFalse((self.home / "calls").exists())

    def test_tampered_backup_blocks_only_its_own_restore(self):
        original = self.runtime.read_bytes()
        self.install()
        Path(f"{self.launcher}.backup-before-wayland-fix").write_text("corrupt")
        self.assertIn("backup", self.shell("revert_all", success=False))
        self.assertEqual(self.launcher.read_text(), "wayland\n")
        self.assertEqual(self.runtime.read_bytes(), original)

    def test_unverified_legacy_backup_cannot_be_adopted(self):
        backup = Path(f"{self.launcher}.backup-before-wayland-fix")
        backup.write_text("old\n")
        original = self.launcher.read_bytes()
        self.shell('patch_cs2_sh "${CS2_SCRIPTS[0]}"',
                   success=False)
        self.assertIn("legacy", self.shell("revert_all", success=False))
        self.assertEqual(self.launcher.read_bytes(), original)
        self.assertEqual(backup.read_text(), "old\n")

    def test_update_at_replacement_survives_apply_and_revert(self):
        self.shell('patch_cs2_sh "${CS2_SCRIPTS[0]}"', success=False, race=True)
        self.assertEqual(self.launcher.read_text(), "update\n")
        self.shell('patch_slr_entry "${SLR_ENTRIES[0]}"')
        self.shell('revert_all', success=False, race=True)
        self.assertEqual(self.runtime.read_text(), "update\n")

    def test_interruption_before_atomic_replace_preserves_original(self):
        original = self.launcher.read_bytes()
        interpreter = self.home / "python3"
        interpreter.write_text("#!/bin/sh\nexit 1\n")
        interpreter.chmod(0o755)
        self.shell('patch_cs2_sh "${CS2_SCRIPTS[0]}"',
                   success=False)
        interpreter.unlink()
        self.assertEqual(self.launcher.read_bytes(), original)
        self.assertEqual(Path(f"{self.launcher}.backup-before-wayland-fix").read_bytes(), original)
        self.shell("revert_all", success=False)
        self.assertEqual(self.launcher.read_bytes(), original)
