from pathlib import Path
import sys
import tempfile


SCRIPT = Path(__file__).resolve().parents[1] / "fix-cs2-wayland"


class Sandbox:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = dict(HOME=tmp.name, XDG_RUNTIME_DIR=tmp.name,
                        PATH=f"{tmp.name}:{Path(sys.executable).parent}:/usr/bin:/bin")
        self.stub("id", "echo 1000")
        self.stub("systemctl", 'echo "$@" >> "$HOME/calls"\n[ "$2" != "$FAIL" ]')

    def write(self, name, data, mode=0o644):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)
        path.chmod(mode)
        return path

    def stub(self, name, body):
        return self.write(name, "#!/bin/sh\n" + body + "\n", 0o755)
