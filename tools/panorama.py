# SPDX-License-Identifier: Apache-2.0
"""Bundle the Portuguese walkthrough, evidence and Replay editor for offline use."""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence"


def build():
    cases = {}
    for suite in ("apps", "sandbox-apps", "lab"):
        rows = (EVIDENCE / (suite + ".jsonl")).read_text(encoding="utf-8").splitlines()
        cases[suite] = [json.loads(line) for line in rows]
    doctors = {backend: json.loads((EVIDENCE / (backend + "-doctor.json")).read_text(encoding="utf-8"))
               for backend in ("cage", "weston")}
    api = runpy.run_path(str(ROOT / "wayprism"))
    fixture = ROOT / "tests/fixtures/qt5ct-625.json"
    capture = json.loads(fixture.read_text(encoding="utf-8"))
    plan = api["fit_plan"](capture, api["replay_steps"](capture))
    after = next(row for row in cases["apps"] if row["app"] == "qt5ct" and row.get("output") == plan["suggested"])
    diff = subprocess.run([sys.executable, "-I", ROOT / "wayprism", "diff", fixture, "-", "--json"],
                          input=json.dumps(after), capture_output=True, text=True, check=False)
    if diff.returncode != 1:
        raise ValueError("Expected the qt5ct example to have a different outcome")
    data = dict(version=api["VERSION"], cases=cases, doctors=doctors, capture=capture, plan=plan,
                after=after, diff=json.loads(diff.stdout), report=api["markdown"](capture, "qt5ct 1.9"),
                editor=(ROOT / "tools/replay.html").read_text(encoding="utf-8"))
    template = (ROOT / "tools/panorama.html.in").read_text(encoding="utf-8")
    # The embedded editor contains its own closing script tag.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("/*WAYPRISM_DATA*/", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("WayPrism-local.html"))
    args = parser.parse_args()
    content = build()
    try:
        with args.output.open("x", encoding="utf-8") as output:
            output.write(content)
    except OSError as error:
        parser.error(f"Cannot create {args.output} ({error.strerror})")
    print(args.output)
