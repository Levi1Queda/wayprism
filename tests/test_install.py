# SPDX-License-Identifier: Apache-2.0
"""Exercise an isolated install and verify that reruns respect existing files."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Install(unittest.TestCase):
    def test_private_prefix(self):
        with tempfile.TemporaryDirectory() as folder:
            prefix = Path(folder) / "test prefix"
            env = dict(os.environ, PREFIX=str(prefix))
            install = [ROOT / "install.sh"]
            subprocess.run(install, cwd=folder, env=env, check=True)
            app = prefix / "bin/wayprism"
            self.assertEqual(app.read_bytes(), (ROOT/"wayprism").read_bytes())
            self.assertIn("WayPrism", subprocess.check_output([app, "--version"], text=True))
            for name in ("LICENSE", "NOTICE"):
                self.assertEqual((ROOT/name).read_bytes(), (prefix/"share/doc/wayprism"/name).read_bytes())
            app.write_text("local edit")
            self.assertNotEqual(subprocess.run(install, cwd=folder, env=env, capture_output=True).returncode, 0)
            self.assertEqual(app.read_text(), "local edit")


if __name__ == "__main__":
    unittest.main()
