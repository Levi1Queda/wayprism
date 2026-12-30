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
