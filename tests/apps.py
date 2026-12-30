# SPDX-License-Identifier: Apache-2.0
"""Opt-in first-window survey of installed Linux applications. No live display."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PROBE = Path(__file__).resolve().parents[1] / "wayprism"
APPS = {
    "foot": ["foot", "-c", "/dev/null", "-S", "-H", "/usr/bin/true"],
    "gnome-calculator": ["gnome-calculator"],
    "gnome-system-monitor": ["gnome-system-monitor"],
    "thunar": ["thunar", "-w", "."],
    "qt5ct": ["qt5ct"],
    "qt6ct": ["qt6ct"],
    "pavucontrol": ["pavucontrol"],
    "ffplay": ["ffplay", "-an", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=10"],
    "writer": ["libreoffice", "--nologo", "--norestore", "--writer"],
}
# Heights observed on Fedora 45. These are test inputs, never pass criteria.
LIMITS = {"gnome-calculator": 616, "gnome-system-monitor": 480, "qt5ct": 626}


def measure(app, backend, size, home, sandbox):
    # Separate fresh profile per run, including each side of the comparison.
    env = dict(PATH=os.environ["PATH"], HOME=str(home), LANG="C.UTF-8",
               XDG_CONFIG_HOME=str(home / "config"), XDG_CACHE_HOME=str(home / "cache"),
               XDG_STATE_HOME=str(home / "state"), XDG_DATA_HOME=str(home / "data"),
               GDK_BACKEND="wayland", GSK_RENDERER="cairo", GSETTINGS_BACKEND="memory",
               GTK_A11Y="none", NO_AT_BRIDGE="1", LIBGL_ALWAYS_SOFTWARE="1",
               QT_QPA_PLATFORM="wayland", QT_WAYLAND_CLIENT_BUFFER_INTEGRATION="shm",
               QT_QUICK_BACKEND="software", SDL_VIDEO_DRIVER="wayland",
               SDL_VIDEODRIVER="wayland", SDL_RENDER_DRIVER="software",
               PULSE_SERVER="unix:" + str(home / "no-audio"), PULSE_CLIENTCONFIG="/dev/null")
    cwd = home / "empty"
    cwd.mkdir()
    cmd = list(APPS[app])
    cmd[0] = "/usr/bin/" + cmd[0]
    if app == "writer":
        # The launcher can restart Writer, which can break a single inherited socket.
        profile = "-env:UserInstallation=" + (home / "office").as_uri()
        subprocess.run([cmd[0], profile, "--headless", "--norestore", "--terminate_after_init"],
                       env=dict(env, SAL_USE_VCLPLUGIN="svp"), cwd=cwd, timeout=20, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cmd[:1] = ["/usr/lib64/libreoffice/program/soffice.bin", profile]
        env["SAL_USE_VCLPLUGIN"] = "gtk3"
    options = ["--weston-size", size] if size else []
    if sandbox:
        options.append("--sandbox")
    child = subprocess.run([sys.executable, "-I", PROBE, "ci", "--json", "--backend", backend,
                            *options, "--", *cmd], env=env, cwd=cwd, capture_output=True, timeout=15)
    row, = json.loads(child.stdout)["runs"]
    if child.returncode != (2 if row["status"] == "runner_error" else int(not row["ok"])):
        raise ValueError("Unexpected CI exit code")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", action="append", choices=APPS, help="repeat to select apps (default all)")
    parser.add_argument("--backend", choices=("cage", "weston", "sway", "all"))
    parser.add_argument("--sandbox", action="store_true",
                        help="require sandbox for every app (excludes Writer's external profile preparation)")
    parser.add_argument("--small", action="store_true", help="also run Weston at 800x480 and 640x360")
    parser.add_argument("--limits", action="store_true", help="also test fixed height boundaries on Weston")
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    if args.repeat < 1 or (args.backend in ("cage", "sway") and (args.small or args.limits)):
        parser.error("use a positive repeat count and enable Weston for output sizes")
    if args.sandbox and args.app and "writer" in args.app:
        parser.error("Writer requires an external initialized profile. No app was started.")
    selected = args.app or [name for name in APPS if not args.sandbox or name != "writer"]
    code = 0
    for app in selected:
        cases = []
        if args.backend in (None, "cage", "all"):
            cases.append(("cage", None))
        if args.backend in ("sway", "all"):
            cases.append(("sway", None))
        if args.backend in (None, "weston", "all"):
            sizes = ["1280x720"]
            if args.small:
                sizes += ["800x480", "640x360"]
            if args.limits and app in LIMITS:
                sizes += [f"800x{LIMITS[app]-1}", f"800x{LIMITS[app]}"]
            cases.extend(("weston", size) for size in dict.fromkeys(sizes))
        for backend, size in cases:
            for attempt in range(1, args.repeat + 1):
                try:
                    with tempfile.TemporaryDirectory() as folder:
                        row = measure(app, backend, size, Path(folder), args.sandbox)
                except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                    row = dict(backend=backend, output=size, ok=False, status="runner_error",
                               message=type(error).__name__)
                print(json.dumps(dict(app=app, attempt=attempt, **row)), flush=True)
                code = max(code, 2 if row["status"] == "runner_error" else int(not row["ok"]))
    return code


if __name__ == "__main__":
    sys.exit(main())
