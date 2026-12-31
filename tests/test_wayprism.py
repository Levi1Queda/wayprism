# WayPrism is distributed under Apache-2.0. See LICENSE and NOTICE.
# Modified by WayPrism contributors from Blood Wayland 0.1.8. See NOTICE.
"""Run with python3 -I tests/test_wayprism.py on Linux."""
import json
import os
from pathlib import Path
import runpy
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
API = runpy.run_path(str(ROOT / "wayprism"))


class Registry(unittest.TestCase):
    def test_sync_snapshot(self):
        def advertise(global_id, version):
            return struct.pack("=4I8sI", 2, 28 << 16, global_id, 8, b"wl_seat", version)

        remove = struct.pack("=3I", 2, (12 << 16) | 1, 9)
        sync = struct.pack("=3I", 3, 12 << 16, 42)
        server, client = socket.socketpair()
        with server, client:
            server.sendall(advertise(9, 8) + advertise(5, 6) + remove + sync + advertise(7, 10))
            self.assertEqual(API["read_registry"](client, 1), {"wl_seat": 6})

    def test_optional_and_required(self):
        versions = dict(API["REQUIRED"])
        self.assertTrue(API["doctor"](versions, [])["ok"])
        self.assertFalse(API["doctor"](versions, [("wl_seat", 1)])["ok"])
        del versions["wl_shm"]
        self.assertFalse(API["doctor"](versions, [])["ok"])

    def test_message_boundaries(self):
        seen = []
        stream = API["Stream"](lambda *args: seen.append(args))
        frame = struct.pack("=3I", 10, (12 << 16) | 3, 14)
        for byte in frame:
            stream.feed(bytes([byte]))
        stream.feed(frame + frame)
        self.assertEqual(seen, [(10, 3, struct.pack("=I", 14))] * 3)

    def test_other_surface_cannot_replace_first(self):
        window = API["FirstWindow"]()
        window.objects[4] = "xdg_wm_base"
        window.request(4, 2, struct.pack("=II", 5, 6))
        window.request(5, 1, struct.pack("=I", 7))
        window.request(7, 0, b"")
        window.request(4, 2, struct.pack("=II", 8, 9))
        window.request(8, 1, struct.pack("=I", 10))
        self.assertIsNone(window.top)
        self.assertEqual(window.surface, 6)
        window.event(1, 1, struct.pack("=I", 6))
        self.assertTrue(window.closed)

    def test_lab_ignores_stale_and_unscaled_buffers(self):
        w = API["OutputLab"]("/unused")
        w.samples.append({"output": "HEADLESS-1"})
        w.output = "HEADLESS-2"
        for cb, scale, width in ((6, 120, 1280), (7, 150, 1280), (8, 150, 1600)):
            w.outstanding[cb] = (scale, (width, 900), (1280, 720))
            w.event(cb, 0, b"")
            w.advance()
            self.assertEqual(w.done, cb == 8)
        self.assertEqual(w.samples[1]["callback"], 8)
        self.assertEqual(w.result["unconfirmed_frames"], 2)

    def test_lab_waits_for_second_output(self):
        w = API["OutputLab"]("/unused")
        w.samples.append({"output": "HEADLESS-1"})
        w.output = "HEADLESS-1"
        w.outstanding[9] = (150, (1600, 900), (1280, 720))
        w.event(9, 0, b"")
        w.advance()
        self.assertFalse(w.done)
        w.output = "HEADLESS-2"
        w.advance()
        self.assertTrue(w.done)


class Fit(unittest.TestCase):
    def setUp(self):
        self.row = json.loads((ROOT / "tests/fixtures/qt5ct-625.json").read_text())

    def fit(self, data, *flags, code=0):
        result = subprocess.run([sys.executable, "-I", ROOT / "wayprism", "fit", "-", "--json", *flags],
                                env={"PATH": ""}, input=json.dumps(data), capture_output=True,
                                text=True, timeout=5)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_offline_from_ci(self):
        self.row.update(hint="PRIVATE", command=["PRIVATE"])
        result = self.fit(dict(format=1, runs=[{"backend": "cage"}, self.row]))
        self.assertEqual(result["suggested"], "800x626")
        self.assertEqual(result["increase"], dict(width=0, height=1))
        self.assertIsNone(result["verified"])
        self.assertIn("Estimate only", API["markdown"](result, None))
        with self.assertRaises(ValueError):
            API["markdown"](dict(result, suggested="PRIVATE"), None)
        self.assertNotIn("PRIVATE", str(result))
        self.assertIn("Suggested Weston output `800x626`", API["markdown"](self.row, None))

    def test_only_final_geometry_and_no_shrink(self):
        self.row["trace"].insert(5, dict(stage="set_window_geometry", width=2000, height=2000))
        self.row["trace"][6].update(width=810, height=620)
        self.assertEqual(self.fit(self.row)["suggested"], "810x625")
        self.row["trace"][6]["height"] = 650
        self.assertEqual(self.fit(self.row)["increase"], dict(width=10, height=25))

    def test_invalid_or_ambiguous_input(self):
        self.assertIsNone(self.fit(dict(format=1, runs=[self.row, self.row]), code=2))
        self.assertIsNone(self.fit(dict(self.row, trace=[]), code=2))
        for i, changes in [(4, dict(fullscreen=False)), (4, dict(width=801)),
                           (5, dict(width=4097)), (5, dict(height=625)), (6, dict(serial=2))]:
            row = json.loads(json.dumps(self.row))
            row["trace"][i].update(changes)
            self.assertIsNone(self.fit(row, "--verify", code=2))
        del self.row["trace"][5]
        self.assertIsNone(self.fit(self.row, code=2))

    def test_no_weston_is_not_verified(self):
        result = self.fit(self.row, "--verify", code=2)
        self.assertIs(result["verified"], False)
        self.assertEqual([r["output"] for r in result["runs"]], ["800x625", "800x626"])
        self.assertIn("Not verified", API["markdown"](result, None))

    def test_verification_requires_matching_baseline_and_same_requests(self):
        plan = API["fit_plan"](self.row, API["replay_steps"](self.row))
        self.row.update(mode="replay", replay=dict(matched=True, source="weston"))
        after = json.loads(json.dumps(self.row))
        after.update(status="complete", ok=True, output="800x626", last_stage="frame.done")
        del after["finding"], after["protocol_error"]
        after["trace"][4]["height"] = 626
        after["trace"].append(dict(stage="frame.done", callback=17))
        after["replay"]["matched"] = False
        pair = dict(format=1, mode="fit", ok=True, verified=True, runs=[self.row, after], **plan)
        self.assertIn("**Verified.**", API["markdown"](pair, None))
        self.row["replay"]["matched"] = False
        with self.assertRaises(ValueError):
            API["markdown"](pair, None)
        self.assertFalse(API["fit_verified"]([self.row, after], plan))
        self.row["replay"]["matched"] = True
        after["trace"][5]["width"] = 799
        self.assertFalse(API["fit_verified"]([self.row, after], plan))


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        cls.probe = shutil.copy(ROOT / "wayprism", cls.work)
        cls.app = cls.work / "test client"
        xml = subprocess.check_output(["pkg-config", "--variable=pkgdatadir", "wayland-protocols"],
                                      text=True).strip() + "/stable/xdg-shell/xdg-shell.xml"
        for mode, output in (("client-header", "xdg-client.h"), ("private-code", "xdg.c")):
            subprocess.run(["wayland-scanner", mode, xml, output], cwd=cls.work, check=True)
        flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "wayland-client"], text=True)
        subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-I.", ROOT / "tests/client.c",
                        "xdg.c", *flags.split(), "-o", cls.app], cwd=cls.work, check=True)

    def probe_json(self, mode, *args, code=0, **env):
        proc = subprocess.run([sys.executable, "-I", self.probe, mode, "--json", *args],
                              cwd=self.work, capture_output=True, text=True, timeout=18,
                              env=dict(os.environ, WAYLAND_DISPLAY="absent", WAYLAND_SOCKET="0",
                                       WAYLAND_DEBUG="1", DISPLAY=":999", TMPDIR=str(self.work), **env))
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn("private test title", proc.stdout + proc.stderr)
        self.assertFalse(list(self.work.glob("wayprism-*")))
        report = json.loads(proc.stdout)
        self.assertEqual(report["ok"], code == 0)
        return report

    @unittest.skipUnless(shutil.which("sway"), "Sway unavailable")
    def test_sway_matrix(self):
        row = self.probe_json("doctor", "--backend", "sway", "--require", "wl_seat")
        self.assertEqual(row["status"], "ready")
        report = self.probe_json("ci", "--backend", "all", "--", self.app, "valid")
        self.assertEqual([r["backend"] for r in report["runs"]], ["cage", "weston", "sway"])
        for r in report["runs"]:
            self.assertEqual(r["last_stage"], "frame.done")
        self.assertIn("Sway · PASS", self.report("--from", "-", saved=json.dumps(report)))
        bad = self.probe_json("ci", "--backend", "sway", "--", self.app, "omit-ack", code=1)
        self.assertEqual(bad["runs"][0]["finding"], "missing_ack_configure")

    def test_sandbox_no_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "cage").symlink_to(shutil.which("cage"))
            marker = folder / "ran"
            for fail_startup in (False, True):
                if fail_startup:
                    (folder / "bwrap").symlink_to("/usr/bin/false")
                row = self.probe_json("ci", "--backend", "cage", "--sandbox", "--",
                                      "/usr/bin/touch", marker, PATH=directory, code=2)["runs"][0]
                self.assertEqual(row["sandbox"], "not_started")
                self.assertEqual(row["status"], "runner_error")
                self.assertFalse(marker.exists())

    def test_sandbox_rejects_live_or_inherited_profile(self):
        for options in (["run"], ["ci", "--inherit-profile"], ["report", "--inherit-profile"]):
            child = subprocess.run([sys.executable, "-I", self.probe, *options, "--sandbox",
                                    "--", self.app, "valid"], capture_output=True)
            self.assertEqual(child.returncode, 2)
            self.assertIn(b"--sandbox requires", child.stderr)

    def require_sandbox(self):
        mandatory = os.getenv("WAYPRISM_TEST_SANDBOX") == "1"
        supported = shutil.which("bwrap") and subprocess.run(
            ["bwrap", "--unshare-all", "--unshare-user", "--disable-userns", "--ro-bind",
             "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64",
             "/lib64", "/usr/bin/true"], capture_output=True).returncode == 0
        if not supported and not mandatory:
            self.skipTest("Bubblewrap or unprivileged user namespaces unavailable")

    def test_sandbox_boundaries(self):
        self.require_sandbox()
        # Positive control first. Use only synthetic canaries and a local listener.
        script = """
import os, socket, sys
from pathlib import Path
s = socket.socket()
s.settimeout(0.5)
reachable = s.connect_ex(("127.0.0.1", int(sys.argv[2]))) == 0
visible = Path(sys.argv[1]).exists()
inherited = "WAYPRISM_TEST_PRIVATE" in os.environ
cwd = Path("host-marker").is_file()
shared_net = os.readlink("/proc/self/ns/net") == sys.argv[3]
shared_pid = os.readlink("/proc/self/ns/pid") == sys.argv[4]
sys.exit(10 + visible + 2*reachable + 4*inherited + 8*cwd + 16*shared_net + 32*shared_pid)
"""
        marker = self.work / "host-marker"
        marker.touch()
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            for flags, expected in (([], 73), (["--sandbox"], 10)):
                row = self.probe_json("ci", "--backend", "cage", *flags, "--", "/usr/bin/python3",
                                      "-I", "-c", script, marker, str(listener.getsockname()[1]),
                                      os.readlink("/proc/self/ns/net"), os.readlink("/proc/self/ns/pid"),
                                      WAYPRISM_TEST_PRIVATE="canary", code=1)["runs"][0]
                self.assertEqual(row["app_exit"], expected)
                if flags:
                    self.assertEqual(row["sandbox"], "active")

    def test_sandbox_window_and_report(self):
        self.require_sandbox()
        selection = "all" if shutil.which("sway") else "cage"
        data = self.probe_json("ci", "--backend", selection, "--sandbox", "--", self.app, "valid")
        for row in data["runs"]:
            self.assertEqual(row["sandbox"], "active")
            self.assertEqual(row["last_stage"], "frame.done")
        md = self.report("--from", "-", saved=json.dumps(data))
        self.assertEqual(md.count("--sandbox"), len(data["runs"]))
        self.assertNotIn(str(self.work), md)
        failure = self.probe_json("ci", "--backend", "weston", "--sandbox", "--",
                                  self.app, "omit-ack", code=1)["runs"][0]
        self.assertEqual(failure["protocol_error"]["code"], 3)

    def test_sandbox_process_outcomes(self):
        self.require_sandbox()
        for expected, script in (("timeout", "import signal;signal.pause()"),
                                 ("crash", "import signal;signal.raise_signal(signal.SIGTERM)"),
                                 ("client_error", "raise SystemExit(1)")):
            row = self.probe_json("ci", "--backend", "cage", "--sandbox", "--timeout", "0.4",
                                  "--", "/usr/bin/python3", "-c", script, code=1)["runs"][0]
            self.assertEqual(row["status"], expected)
            self.assertEqual(row["sandbox"], "active")

    def replay_json(self, case, *options, code=0, stdin=None):
        proc = subprocess.run([sys.executable, "-I", self.probe, "replay", case, "--json", *options],
                              input=stdin, text=True, capture_output=True, cwd=self.work, timeout=25,
                              env=dict(os.environ, WAYLAND_DISPLAY="absent", WAYLAND_SOCKET="0",
                                       WAYLAND_DEBUG="1", TMPDIR=str(self.work)))
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        self.assertFalse(list(self.work.glob("wayprism-*")))
        return json.loads(proc.stdout)

    def test_replay_portable_without_original_client(self):
        app = shutil.copy(self.app, self.work / "throwaway")
        case = self.work / "portable.json"
        original = self.probe_json("record", "-o", case, "--", app, "valid")
        Path(app).unlink()
        self.assertEqual(json.loads(case.read_text()), original)
        self.assertNotIn(str(self.work), case.read_text())
        self.assertNotIn("private test title", case.read_text())
        self.assertEqual(original["backend"], "cage")
        replay = self.replay_json(case, "--backend", "weston")
        self.assertTrue(replay["matched"] and replay["ok"])
        self.assertEqual(replay["runs"][0]["last_stage"], "frame.done")
        self.assertEqual(replay["runs"][0]["shm"], original["shm"])

    def test_replay_real_capture_without_qt(self):
        case = ROOT / "tests/fixtures/qt5ct-625.json"
        original = self.replay_json(case, "--expect-match")
        self.assertEqual(original["runs"][0]["finding"], "geometry_exceeds_fullscreen")
        fixed = self.replay_json(case, "--weston-size", "800x626")
        self.assertTrue(fixed["ok"])
        self.assertFalse(fixed["matched"])
        verification = subprocess.check_output([sys.executable, "-I", self.probe, "fit", case, "--verify", "--json"],
                                               timeout=20, text=True)
        self.assertTrue(json.loads(verification)["verified"])
        self.assertIn("**Verified.**", self.report("--from", "-", saved=verification))
        if shutil.which("sway"):
            rows = self.replay_json(case, "--backend", "all", code=1)["runs"]
            self.assertEqual([r["backend"] for r in rows], ["cage", "weston", "sway"])
            self.assertTrue(rows[1]["replay"]["matched"])

    def test_replay_missing_ack(self):
        case = self.work / "missing-ack.json"
        row = self.probe_json("record", "--backend", "weston", "-o", case,
                              "--", self.app, "omit-ack", code=1)
        result = self.replay_json(case, code=1)
        self.assertTrue(result["matched"])
        self.assertFalse(result["ok"])
        actual = result["runs"][0]
        self.assertEqual(actual["protocol_error"]["code"], 3)
        self.assertEqual(actual["finding"], "missing_ack_configure")
        self.assertEqual(actual["last_stage"], "commit.buffer")
        self.assertNotIn("ack_configure", [e["stage"] for e in actual["trace"]])
        self.assertTrue(self.replay_json(case, "--expect-match")["matched"])
        self.assertEqual(json.loads(case.read_text()), row)

    def test_replay_rebinds_serial_and_ignores_commands(self):
        row = self.probe_json("run", "--backend", "weston", "--", self.app, "valid")
        for e in row["trace"]:
            if "serial" in e:
                e["serial"] = 4000000000
        marker = self.work / "unexpected"
        row["command"] = ["/usr/bin/touch", str(marker)]
        replay = self.replay_json("-", stdin=json.dumps(row))
        self.assertFalse(marker.exists())
        events = {e["stage"]: e for e in replay["runs"][0]["trace"]}
        self.assertNotEqual(events["configure"]["serial"], 4000000000)
        self.assertEqual(events["ack_configure"]["serial"], events["configure"]["serial"])

    def test_replay_ci_selection_and_changed_outcome(self):
        data = self.probe_json("ci", "--weston-size", "640x360", "--", self.app, "oversize", code=1)
        text = json.dumps(data)
        same = self.replay_json("-", "--source", "weston", "--expect-match", stdin=text)
        self.assertTrue(same["matched"])
        self.assertEqual(same["runs"][0]["protocol_error"]["code"], 4)
        self.assertEqual(same["runs"][0]["output"], "640x360")
        changed = self.replay_json("-", "--source", "weston", "--weston-size", "640x720",
                                   "--expect-match", stdin=text, code=1)
        self.assertTrue(changed["ok"])
        self.assertFalse(changed["matched"])
        md = self.report("--from", "-", saved=json.dumps(changed))
        self.assertIn("changed versus weston", md)
        self.assertIn("wayprism replay", md)
        self.assertNotIn("./my-app", md)

    def test_replay_rejects_bad_input_before_launch(self):
        row = self.probe_json("run", "--headless", "--", self.app, "valid")
        bad_ack = json.loads(json.dumps(row))
        next(e for e in bad_ack["trace"] if e["stage"] == "ack_configure")["serial"] += 1
        cases = [bad_ack, dict(row, format=2), dict(row, shm={"width": 100000, "height": 10}),
                 dict(row, trace=row["trace"] + [{"stage": "shell"}]), dict(row, trace=[]),
                 dict(row, status="crash"), dict(format=1, runs=[row, row])]
        for bad in cases:
            proc = subprocess.run([sys.executable, "-I", self.probe, "replay", "-"],
                                  input=json.dumps(bad), text=True, capture_output=True,
                                  env={"PATH": ""}, cwd=self.work, timeout=3)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(proc.stdout, "")

    def test_record_refuses_to_overwrite_or_save_incomplete_trace(self):
        case = self.work / "protected.json"
        for existing in [True, False]:
            if existing:
                case.write_text("preserve")
            proc = subprocess.run([sys.executable, "-I", self.probe, "record", "-o", case,
                                   "--", "/usr/bin/true"], text=True, capture_output=True, timeout=8)
            self.assertEqual(proc.returncode, 2)
            if existing:
                self.assertEqual(case.read_text(), "preserve")
                case.unlink()
            else:
                self.assertFalse(case.exists())

    def test_lab_report_without_sway(self):
        row = self.probe_json("lab", "--", self.app, "valid", PATH="", code=2)
        self.assertEqual(row["status"], "runner_error")
        self.assertIn("runner_error", self.report("--from", "-", saved=json.dumps(row)))

    def test_diff_ignores_local_ids(self):
        original = ROOT / "tests/fixtures/qt5ct-625.json"
        before = json.loads(original.read_text())
        after = self.work / "renumbered.json"
        for event in before["trace"]:
            for field in ("surface", "xdg_surface", "callback", "buffer", "serial"):
                if field in event:
                    event[field] += 123
        before["protocol_error"]["id"] += 10
        after.write_text(json.dumps(before))
        args = [sys.executable, "-I", self.probe, "diff", original, after, "--json"]
        self.assertFalse(json.loads(subprocess.check_output(args))["different"])
        before["trace"][4]["height"] += 1
        after.write_text(json.dumps(before))
        result = subprocess.run(args, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["first_change"]["step"], 5)

    def test_diff_detects_wrong_output_at_same_scale(self):
        data = {"format": 1, "mode": "lab", "backend": "sway", "ok": True,
                "status": "complete", "last_stage": "output.frame",
                "trace": [{"stage": "output.frame", "callback": 42}],
                "samples": [{"scale_120": 150, "output": "HEADLESS-2",
                             "buffer": [1600, 900], "viewport": [1280, 720]}]}
        before, after = self.work / "lab-before.json", self.work / "lab-after.json"
        before.write_text(json.dumps(data))
        data["samples"][0]["output"] = "HEADLESS-1"
        after.write_text(json.dumps(data))
        proc = subprocess.run([sys.executable, "-I", self.probe, "diff", before, after, "--json"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("samples", json.loads(proc.stdout)["fields"])

    def test_minimize_preserves_error_and_finding(self):
        original = ROOT / "tests/fixtures/qt5ct-625.json"
        target = self.work / "min.json"
        args = [sys.executable, "-I", self.probe, "minimize", original, "-o", target]
        subprocess.run(args, capture_output=True, check=True, timeout=20)
        data = json.loads(target.read_text())
        self.assertTrue(data["replay"]["matched"])
        self.assertEqual(data["finding"], "geometry_exceeds_fullscreen")
        self.assertEqual(data["protocol_error"]["code"], 4)
        self.assertNotIn("set_min_size", [event["stage"] for event in data["trace"]])
        self.assertTrue(self.replay_json(target, "--expect-match")["matched"])
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)

    @unittest.skipUnless(os.getenv("WAYPRISM_TEST_LAB") == "1", "opt-in Sway output lab with foot")
    def test_lab_foot(self):
        row = self.probe_json("lab", "--sandbox", "--", "/usr/bin/foot", "-c", "/dev/null",
                              "-S", "-H", "/usr/bin/true")
        self.assertEqual([s["output"] for s in row["samples"]], ["HEADLESS-1", "HEADLESS-2"])
        self.assertEqual([s["scale_120"] for s in row["samples"]], [120, 150])
        self.assertIn("output.disable", [e["stage"] for e in row["trace"]])
        self.assertIn("150/120", self.report("--from", "-", saved=json.dumps(row)))

    def test_ci_profiles(self):
        script = """
import os
from pathlib import Path
for key in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME",
            "XDG_STATE_HOME", "XDG_RUNTIME_DIR", "TMPDIR"):
    folder = Path(os.environ[key])
    (folder / ("marker_" + key)).touch(exist_ok=False)
"""
        fake = self.work / "fake-home"
        fake.mkdir()
        result = self.probe_json("ci", "--", sys.executable, "-I", "-c", script,
                                 HOME=str(fake), XDG_CONFIG_HOME=str(fake), code=1)
        for row in result["runs"]:
            self.assertEqual(row["profile"], "temporary")
            self.assertEqual(row["app_exit"], 0)
        self.assertFalse(list(fake.iterdir()))

    def test_opt_in_profile(self):
        script = "import os,sys;sys.exit(0 if os.environ['HOME']==sys.argv[1] else 1)"
        result = self.probe_json("ci", "--inherit-profile", "--", sys.executable, "-I", "-c",
                                 script, self.work, HOME=str(self.work), code=1)
        self.assertTrue(all(r["app_exit"] == 0 and r["profile"] == "inherited" for r in result["runs"]))

    def report(self, *args, saved=None, code=0):
        proc = subprocess.run([sys.executable, "-I", self.probe, "report", *args], cwd=self.work,
                              input=saved, text=True, capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout

    def test_report_live(self):
        md = self.report("--app", "Example", "--weston-size", "640x360", "--", self.app, "oversize", code=1)
        for visible in ("Example", "Cage · PASS", "Weston 640x360 · FAIL", "geometry_exceeds_fullscreen",
                        "invalid_surface_state", "commit.buffer", "640x616", "temporary"):
            self.assertIn(visible, md)
        for hidden in ("private test title", str(self.work), "test client", "oversize"):
            self.assertNotIn(hidden, md)

    def test_report_offline(self):
        data = self.probe_json("ci", "--backend", "weston", "--", self.app, "omit-ack", code=1)
        data["runs"][0].update(hint="PRIVATE", message="PRIVATE", args=["PRIVATE"])
        source = self.work / "saved.json"
        source.write_text(json.dumps(data))
        out = self.work / "report.md"
        self.report("--from", source, "-o", out)
        md = out.read_text()
        self.assertNotIn("PRIVATE", md)
        self.assertIn("missing_ack_configure", md)
        self.assertIn("unconfigured_buffer", md)
        self.report("--from", source, "-o", out, code=2)
        self.assertEqual(md, out.read_text())
        self.assertEqual(md, self.report("--from", "-", saved=source.read_text()))
        self.report("--from", source, "--", self.app, "valid", code=2)

    def test_doctor_report(self):
        data = self.probe_json("doctor", "--headless", "--require", "private_global", code=1)
        md = self.report("--from", "-", saved=json.dumps(data))
        self.assertIn("requirements_failed", md)
        self.assertIn("wl_shm", md)
        self.assertNotIn("private_global", md)

    def test_invalid_report(self):
        for content in ("{", "[]", '{"format":2}', '{"format":1,"ok":true,"runs":[]}',
                        '{"format":1,"ok":true,"backend":"cage","status":"complete","trace":[]}'):
            self.assertEqual("", self.report("--from", "-", saved=content, code=2))

    def test_doctor(self):
        self.probe_json("doctor", "--headless", "--require", "wl_compositor:1")
        row = self.probe_json("doctor", "--backend", "weston", "--require", "wp_not_present",
                              "--require", "wl_shm:100", code=1)
        checks = {c["interface"]: c for c in row["checks"]}
        self.assertEqual(checks["wp_not_present"]["status"], "missing")
        self.assertEqual(checks["wl_shm"]["status"], "too_old")
        self.assertIn("v100", checks["wl_shm"]["impact"])

    def test_run(self):
        row = self.probe_json("run", "--headless", "--", self.app, "valid")
        self.assertEqual(row["last_stage"], "frame.done")
        self.assertEqual(row["shm"], {"width": 640, "height": 360})
        events = {event["stage"]: event for event in row["trace"]}
        self.assertEqual(events["configure"]["serial"], events["ack_configure"]["serial"])
        self.assertEqual(events["frame.request"]["callback"], events["frame.done"]["callback"])

    def test_both(self):
        rows = self.probe_json("ci", "--", self.app, "valid")["runs"]
        self.assertEqual([(r["backend"], r["status"]) for r in rows],
                         [("cage", "complete"), ("weston", "complete")])

    def test_recreate_before_buffer(self):
        row = self.probe_json("run", "--headless", "--", self.app, "recreate")
        windows = [e for e in row["trace"] if e["stage"] == "toplevel"]
        self.assertEqual(len(windows), 2)
        self.assertEqual(windows[0]["surface"], windows[1]["surface"])
        self.assertEqual(row["last_stage"], "frame.done")

    def test_recreated_role_needs_own_ack(self):
        row = self.probe_json("run", "--headless", "--", self.app, "recreate-omit-ack", code=1)
        self.assertEqual(row["finding"], "missing_ack_configure")
        self.assertEqual(row["last_stage"], "commit.buffer")

    def test_only_committed_geometry_counts(self):
        row = self.probe_json("run", "--backend", "weston", "--weston-size", "640x360",
                              "--", self.app, "revise")
        sizes = [e["height"] for e in row["trace"] if e["stage"] == "set_window_geometry"]
        self.assertEqual(sizes, [616, 360])
        self.assertNotIn("finding", row)

    def test_fullscreen_width_only(self):
        row = self.probe_json("run", "--backend", "weston", "--weston-size", "320x360",
                              "--", self.app, "valid", code=1)
        self.assertEqual(row["finding"], "geometry_exceeds_fullscreen")
        self.assertEqual(row["protocol_error"]["code"], 4)

    def test_implicit_geometry_does_not_guess_from_pixels(self):
        row = self.probe_json("run", "--backend", "weston", "--weston-size", "640x320",
                              "--", self.app, "implicit", code=1)
        self.assertEqual(row["protocol_error"]["code"], 4)
        self.assertNotIn("finding", row)

    def test_missing_ack(self):
        rows = self.probe_json("ci", "--", self.app, "omit-ack", code=1)["runs"]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["last_stage"], "commit.buffer")
            self.assertEqual(row["finding"], "missing_ack_configure")
            self.assertNotIn("ack_configure", [event["stage"] for event in row["trace"]])
        error = rows[1]["protocol_error"]
        self.assertEqual((error["interface"], error["code"]), ("xdg_surface", 3))

    def test_fullscreen_limit(self):
        small = self.probe_json("ci", "--weston-size", "640x360", "--", self.app, "oversize", code=1)
        cage, weston = small["runs"]
        self.assertTrue(cage["ok"])
        self.assertEqual(weston["finding"], "geometry_exceeds_fullscreen")
        self.assertIn("640x616", weston["hint"])
        self.assertEqual(weston["protocol_error"]["code"], 4)
        self.probe_json("ci", "--weston-size", "640x720", "--", self.app, "oversize")

    def test_missing_runner_keeps_peer_result(self):
        (self.work / "cage").symlink_to(shutil.which("cage"))
        rows = self.probe_json("ci", "--", self.app, "valid", PATH=str(self.work), code=2)["runs"]
        self.assertTrue(rows[0]["ok"])
        self.assertEqual(rows[1]["status"], "runner_error")

    def test_exit_reasons(self):
        for expected, script in (("timeout", "import signal;signal.pause()"),
                                 ("crash", "import signal;signal.raise_signal(signal.SIGTERM)"),
                                 ("client_closed", "print('frame.done')")):
            row = self.probe_json("ci", "--backend", "weston", "--timeout", "0.4", "--",
                                  sys.executable, "-I", "-c", script, code=1)["runs"][0]
            self.assertEqual(row["status"], expected)
            self.assertNotIn("protocol_error", row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
