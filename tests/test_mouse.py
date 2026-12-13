import os
import pty
import select
import subprocess
import unittest

from test_diagnostics import GameFixture


class MouseTest(GameFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.running()
        self.native = self.home / ".steam/root"
        self.native.parent.mkdir()
        self.native.symlink_to(self.home)
        self.write("steamapps/appmanifest_730.acf", '"StateFlags" "4" "buildid" "1"')
        self.write(self.game / "csgo/maps/de_dust2.vpk", "")
        self.write("proc/meminfo", "MemAvailable: 8000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")
        self.stub("pgrep", "[ -f active ] || exit 1\necho 425")
        self.script.write_text(self.script.read_text().replace(
            "from pathlib import Path", "from pathlib import Path\n" + FIXTURES))

    def snap(self):
        root = self.home / "snap/steam/common/.local/share/Steam"
        root.mkdir(parents=True)
        apps = self.home / "steamapps"
        apps.symlink_to(apps.rename(root / "steamapps"))
        maps = self.home / "proc/425/maps"
        maps.write_text(maps.read_text().replace(str(apps), str(root / "steamapps")))
        self.env["STEAM_DIR"] = str(root)

    def run_test(self, scenario="", votes="yes 1\nyes 2\n"):
        self.env["SCENARIO"] = scenario
        return subprocess.run([self.script, "--test"], env=self.env, cwd=self.home, text=True,
                              input=votes, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=5)

    def test_existing_game_is_left_alone(self):
        self.write("active", "")
        result = self.run_test()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already running", result.stdout)
        self.assertNotIn("launch:", result.stdout)
        self.assertNotIn("signal:", result.stdout)

    def test_two_verified_swapless_sessions(self):
        result = self.run_test()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("launch: -applaunch 730 -insecure +map de_dust2"), 2)
        self.assertEqual(result.stdout.count("Alt+Tab"), 2)
        self.assertIn("PASS", result.stdout)

    def test_terminal_countdown_restarts_each_round_and_stays_out_of_logs(self):
        result = self.run_test("terminal")
        self.assertEqual(result.returncode, 0, result.stdout)
        for number in (1, 2):
            lines = [line for line in result.stdout.splitlines() if line.startswith(f"Round {number}: ")]
            self.assertEqual(len(lines), 90)
            self.assertIn("01:30", lines[0])
            self.assertIn("01:29", lines[1])
            self.assertIn("00:01", lines[-1])
            self.assertIn("Keep playing", lines[-1])
            self.assertIn("do not quit", lines[-1])
        self.assertNotIn("01:29", self.run_test().stdout)

    def test_snap_exit_one_precedes_owned_game_by_four_seconds(self):
        self.snap()
        result = self.run_test("delayed")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("launch:"), 2)

    def test_ready_instructions_and_critical_notification_once_per_live_check(self):
        result = self.run_test()
        self.assertEqual(result.returncode, 0, result.stdout)
        output = result.stdout
        self.assertEqual(output.count("Keep playing; do not quit"), 2)
        self.assertEqual(output.count("notify-send"), 2)
        for number in (1, 2):
            message = f"Round {number} READY: Wayland verified. Alt+F4 after testing; type {number} only at the prompt."
            self.assertEqual(output.count(message), 2)
            self.assertIn(f"at 90: notify-send -u critical CS2 {message}", output)
            self.assertLess(output.index(message), output.index(f"Type {number} or yes"))

    def test_missing_notifier_or_desktop_does_not_block_confirmation(self):
        for scenario in ("missing_notify", "no_desktop"):
            with self.subTest(scenario=scenario):
                result = self.run_test(scenario)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(result.stdout.count("READY"), 2)
                self.assertIn("PASS", result.stdout)

    def test_unknown_client_does_not_launch_native_by_default(self):
        self.native.unlink()
        self.assertNotIn("launch:", self.failed())

    def test_external_library_uses_snap_client_and_shader_log(self):
        self.native.unlink()
        root = self.home / "snap/steam/common/.local/share/Steam"
        self.write(root / "steamapps/libraryfolders.vdf", f'"path" "{self.home}"')
        self.env["STEAM_DIR"] = str(root)
        result = self.run_test("shader")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("client: /snap/bin/steam", result.stdout)
        del self.env["STEAM_DIR"]
        self.write("steam/steamapps/libraryfolders.vdf", f'"path" "{self.home}"')
        self.assertNotIn("launch:", self.failed())

    def test_only_snap_exit_one_gets_grace(self):
        self.assertIn("exit status 1", self.failed("delayed"))
        self.snap()
        self.assertIn("exit status 2", self.failed("fatal"))

    def test_snap_failure_without_fresh_730_activity_stops_promptly(self):
        self.snap()
        self.write("snap/steam/common/.local/share/Steam/logs/console_log.txt",
                   "GameAction [AppID 730,] LaunchApp failed with AppError_19 \n")
        output = self.failed("silent")
        self.assertIn("exit status 1", output)
        self.assertEqual(output.count("launch:"), 1)

    def test_snap_shader_processing_can_outlast_grace(self):
        self.snap()
        result = self.run_test("shader")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("launch:"), 2)

    def test_waits_for_app_running_to_clear_before_prompt(self):
        result = self.run_test("settle")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("Alt+Tab"), 2)

    def test_stuck_app_running_never_prompts(self):
        output = self.failed("stuck")
        self.assertIn("still reports CS2 running", output)
        self.assertNotIn("Alt+Tab", output)

    def failed(self, *args):
        result = self.run_test(*args)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("PASS", result.stdout)
        self.assertNotIn("Traceback", result.stdout)
        return result.stdout

    def test_pressure_while_discovering_game_or_waiting_on_wrapper(self):
        for scenario in ("discover", "wrapper", "wrapper_game"):
            with self.subTest(scenario=scenario):
                self.write("proc/meminfo", "MemAvailable: 8000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")
                output = self.failed(scenario)
                self.assertIn("Low memory", output)
                self.assertEqual(output.count("signal:"), int(scenario == "wrapper_game"))
                self.assertNotIn("90 seconds reached", output)

    def test_pressure_after_verification_stops_only_owned_game(self):
        for scenario in ("ram", "swap"):
            with self.subTest(scenario=scenario):
                output = self.failed(scenario)
                self.assertIn("90 seconds reached", output)
                self.assertEqual(output.count("signal:"), 1)
                self.assertNotIn("Alt+Tab", output)
                self.write("proc/meminfo", "MemAvailable: 8000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")

    def test_update_retry_waits_for_complete_new_build(self):
        self.write("logs/console_log.txt", "GameAction [AppID 730,] LaunchApp failed with AppError_19 \n")
        result = self.run_test("update")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("launch:"), 3)
        self.assertIn("build 2", result.stdout)

    def test_second_update_error_does_not_loop(self):
        self.assertEqual(self.failed("repeat").count("launch:"), 2)

    def test_known_bad_exit_after_verification_never_prompts(self):
        for scenario in ("crash", "abort", "log_crash", "log_exit", "wrapper_failure"):
            with self.subTest(scenario=scenario):
                output = self.failed(scenario)
                self.assertIn("90 seconds reached", output)
                self.assertNotIn("Alt+Tab", output)

    def test_round_digit_and_corrections_do_not_relaunch(self):
        result = self.run_test("", "2\n\n1\nyes 1\nyes 2\n")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.count("launch:"), 2)
        self.assertIn("normal", result.stdout)
        self.assertIn("intentionally", result.stdout)
        self.assertIn("horizontal AND vertical", result.stdout)
        self.assertIn("PASS", result.stdout)

    def test_no_eof_and_duplicate_cannot_confirm(self):
        for votes, launches in (("no\n1\n2\n", 1), ("", 1), ("yes 1\nyes 1\n", 2)):
            self.assertEqual(self.failed("", votes).count("launch:"), launches)

    def test_pasted_second_vote_is_flushed_from_terminal(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        self.env["SCENARIO"] = ""
        with subprocess.Popen([self.script, "--test"], cwd=self.home, env=self.env,
                              stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            try:
                output = b""
                for number, response in ((1, b"1\n2\n"), (2, b"no\n")):
                    prompt = f"yes {number} to confirm, no to stop: ".encode()
                    while prompt not in output:
                        self.assertTrue(select.select([proc.stdout], [], [], 3)[0], output)
                        chunk = os.read(proc.stdout.fileno(), 4096)
                        self.assertTrue(chunk, output)
                        output += chunk
                    os.write(master, response)
                output += proc.communicate(timeout=3)[0]
                self.assertNotIn(b"PASS", output)
                self.assertIn(b"Round not confirmed", output)
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_early_exit_or_failed_live_check_never_prompts(self):
        early = self.failed("early")
        self.assertIn("exited after 82 seconds", early)
        self.write("sockets", "")
        failed = self.failed()
        self.assertIn("Live Wayland verification failed", failed)
        for output in (early, failed):
            self.assertNotIn("Alt+Tab", output)
            self.assertNotIn("READY", output)
            self.assertNotIn("90 seconds reached", output)
            self.assertNotIn("notify-send", output)

    def test_unrelated_offline_session_never_signalled(self):
        self.snap()
        output = self.failed("unrelated")
        self.assertIn("Unrelated", output)
        self.assertNotIn("signal:", output)

    def test_changed_build_after_second_check_invalidates_pair(self):
        self.assertEqual(self.failed("changed").count("Alt+Tab"), 1)

    def test_changed_sdl_invalidates_pair(self):
        self.assertEqual(self.failed("sdl").count("Alt+Tab"), 1)

    def test_changed_sniper_invalidates_pair(self):
        self.write("steamapps/common/SteamLinuxRuntime_sniper/_v2-entry-point", "stock")
        self.assertIn("changed", self.failed("sniper"))


FIXTURES = """
import signal, termios, select, time
scenario = os.environ["SCENARIO"]
sys.stderr.isatty = lambda: scenario == "terminal"
active = Path("active")
clock = 0
requests = 0
manifest = Path("steamapps/appmanifest_730.acf")
console = Path(os.environ.get("STEAM_DIR", ".")) / "logs/console_log.txt"
time.monotonic = lambda: clock
def tick(seconds):
    global clock
    clock += seconds
    if clock == 2 and scenario in ("wrapper", "discover", "wrapper_game"):
        Path("proc/meminfo").write_text("MemAvailable: 1 kB\\nSwapTotal: 0 kB\\nSwapFree: 0 kB\\n")
    if clock >= 4 and scenario in ("wrapper", "discover"):
        sys.exit("missed pressure")
    if scenario == "settle" and clock == 98:
        manifest.write_text('"StateFlags" "4" "buildid" "1"')
    if scenario in ("delayed", "fatal", "unrelated") and clock == 4:
        active.touch()
    if scenario == "silent" and clock > 15:
        sys.exit("exceeded launch grace")
    if scenario in ("silent", "shader") and clock == 2:
        console.parent.mkdir(exist_ok=True)
        app = 730 if scenario == "shader" else 731
        with console.open("a") as log:
            print(f"GameAction [AppID {app}, ActionID 1] : LaunchApp changed task to ProcessingShaderCache", file=log)
    if scenario == "shader" and clock == 20:
        active.touch()
    if not active.exists() and scenario in ("update", "repeat"):
        if clock == 1:
            manifest.write_text(f'"StateFlags" "6" "buildid" "{requests+1}"')
        if clock == 2:
            manifest.write_text(f'"StateFlags" "4" "buildid" "{requests+1}"')
        if clock > 4:
            clock = 2000
time.sleep = tick
os.pidfd_open = lambda pid: os.open(os.devnull, os.O_RDONLY)
def poll(read, write, error, timeout):
    tick(timeout)
    if clock == 92 and scenario in ("ram", "swap"):
        ram = 100000 if scenario == "ram" else 8000000
        swap = 0 if scenario == "ram" else 4000000
        Path("proc/meminfo").write_text(f"MemAvailable: {ram} kB\\nSwapTotal: {swap} kB\\nSwapFree: 0 kB\\n")
    if clock == 93 and scenario == "changed" and requests == 2:
        manifest.write_text('"StateFlags" "4" "buildid" "2"')
    if clock >= (82 if scenario == "early" else 115 if scenario == "shader" else 95):
        active.unlink(missing_ok=True)
        console.parent.mkdir(exist_ok=True)
        if scenario == "log_crash":
            console.write_text("cs2[425]: Segmentation fault (core dumped)")
        elif scenario == "log_exit":
            console.with_name("gameprocess_log.txt").write_text("AppID 730, PID 425, exit code 134")
        else:
            with console.with_name("gameprocess_log.txt").open("a") as log:
                print("AppID 730 no longer tracking PID 425, exit code -1", file=log)
                print("AppID 730 no longer tracking PID 400, exit code 0", file=log)
        if scenario in ("settle", "stuck"):
            manifest.write_text('"StateFlags" "68" "buildid" "1"')
        return read, [], []
    return [], [], []
select.select = poll
def waitid(*args):
    if scenario in ("crash", "abort"):
        import types
        return types.SimpleNamespace(si_code=os.CLD_DUMPED if scenario == "crash" else os.CLD_EXITED,
                                     si_status=11 if scenario == "crash" else 1)
    raise ChildProcessError
os.waitid = waitid
if not os.isatty(3):
    os.isatty = lambda fd: True
    termios.tcflush = lambda *args: None
def stop(fd, sig):
    print("signal:", fd, sig)
    active.unlink()
signal.pidfd_send_signal = stop
real_run = subprocess.run
def run(args, **kw):
    if args[0] in ("pgrep", "ss"):
        return real_run(args, **kw)
    global clock, requests
    requests += 1
    if requests == 2 and scenario in ("update", "repeat") and clock < 2:
        sys.exit("premature retry")
    clock = 0
    print("client:", args[0])
    print("launch:", *args[1:])
    if scenario == "repeat" or (scenario == "update" and requests == 1):
        Path("logs").mkdir(exist_ok=True)
        with Path("logs/console_log.txt").open("a") as log:
            print("GameAction [AppID 730,] LaunchApp failed with AppError_19 ", file=log)
        return subprocess.CompletedProcess(args, 0)
    active.touch()
    if scenario in ("wrapper", "discover"):
        active.unlink()
    if requests == 2 and scenario == "sdl":
        next(Path("steamapps").rglob("libSDL3.so.0")).write_text("new")
    if requests == 2 and scenario == "sniper":
        next(Path("steamapps").rglob("_v2-entry-point")).write_text("patched")
    if scenario == "unrelated":
        args = args[:-1]
    Path("proc/425/cmdline").write_bytes(b"cs2\\0" + b"\\0".join(os.fsencode(a) for a in args[3:]) + b"\\0")
    if scenario in ("delayed", "silent", "shader", "fatal", "unrelated"):
        active.unlink()
        result = subprocess.CompletedProcess(args, 2 if scenario == "fatal" else 1)
        if kw.get("check"):
            result.check_returncode()
        return result
    return subprocess.CompletedProcess(args, 0)
subprocess.run = run
real_popen = subprocess.Popen
def popen(args, **kw):
    if args[0] in ("pgrep", "ss"):
        return real_popen(args, **kw)
    if args[0] == "notify-send":
        assert not kw.get("shell")
        assert all(kw.get(key) == subprocess.DEVNULL for key in ("stdin", "stdout", "stderr"))
        if scenario == "missing_notify":
            raise FileNotFoundError
        if scenario == "no_desktop":
            return subprocess.CompletedProcess(args, 1)
        print(f"at {clock}:", *args)
        return object()
    process = run(args, **kw)
    process.poll = lambda: (2 if scenario == "wrapper_failure" and clock >= 95 else
                            None if scenario in ("wrapper", "wrapper_game") else process.returncode)
    return process
subprocess.Popen = popen
"""
