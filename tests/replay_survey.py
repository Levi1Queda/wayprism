# SPDX-License-Identifier: Apache-2.0
"""Re-run the published JSONL cases on their original private backends."""
import collections
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    counts = collections.Counter()
    for name in ("apps", "sandbox-apps"):
        path = ROOT / "docs/evidence" / (name + ".jsonl")
        for index, line in enumerate(path.read_text().splitlines(), 1):
            original = json.loads(line)
            # foot exited without an XDG toplevel on seatless Weston.
            if original["last_stage"] == "registry" and original["status"] == "client_error":
                counts["no_window"] += 1
                continue
            proc = subprocess.run([sys.executable, "-I", ROOT / "wayprism", "replay", "-",
                                   "--json", "--expect-match"], input=line, text=True,
                                  capture_output=True, timeout=20)
            if proc.returncode:
                counts["failed"] += 1
                print(f"{name} line {index} ({original['app']})", proc.stderr or proc.stdout,
                      file=sys.stderr)
                continue
            result = json.loads(proc.stdout)
            row, = result["runs"]
            if (not result["matched"] or row["status"] != original["status"]
                    or row["backend"] != original["backend"]):
                raise ValueError(f"Unexpected match at {name} line {index}")
            counts[row["status"]] += 1
    print(json.dumps(counts, sort_keys=True))
    return int(bool(counts["failed"]) or not counts["complete"] or not counts["protocol_error"])


if __name__ == "__main__":
    sys.exit(main())
