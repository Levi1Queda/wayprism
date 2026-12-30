# WayPrism and Doctor

[Overview](../../README.md) · [CI](CI.md) · [Diagnostics](DIAGNOSIS.md)

## Setup and removal

Use Linux with Python 3.9+ and Unix socket descriptor passing. The CLI runs
directly from a checkout. If your archive tool drops executable permissions,
use `python3 -I wayprism` or `sh install.sh`. No package manager or root
access is needed to install the script itself.

```sh
./install.sh
export PATH="$HOME/.local/bin:$PATH"
wayprism --version
```

The default prefix is `$HOME/.local`. Set an absolute destination with
`PREFIX="$HOME/tools" ./install.sh` if needed. For an upgrade, try a new
prefix first. To uninstall, remove only the files you installed after
checking their paths. Under your prefix these are `bin/wayprism`,
`share/doc/wayprism/LICENSE` and `share/doc/wayprism/NOTICE`.
Include [LICENSE](../../LICENSE) and [NOTICE](../../NOTICE) when redistributing.

## Select a display

- By default, Doctor and run connect to `WAYLAND_DISPLAY`, falling back
  to `wayland-0`. Relative names resolve under `XDG_RUNTIME_DIR`. An app
  may open a window on your desktop.
- `--headless` and `--backend cage` use private Cage with wlroots headless
  and Pixman. Check availability with `command -v cage`.
- `--backend sway` starts Sway with wlroots headless, Pixman and a private
  config requesting 1280 × 720. User startup commands and Xwayland are disabled.
- `--backend weston` requires Weston with headless, Pixman and kiosk shell.
  It requests fullscreen windows. Use `weston --version` to check the binary.
  Output defaults to 1280x720. `--weston-size WIDTHxHEIGHT` accepts dimensions
  from 1 to 4096 and only affects Weston.

## Doctor

```sh
wayprism doctor --backend cage --require wl_seat
wayprism doctor --backend weston --require wl_compositor:4 --json
```

Doctor reads registry announcements and removals through a sync barrier
without requesting input or opening a window. It keeps the highest advertised
version of each interface. It requires at least version 1 of `wl_compositor`,
`wl_shm` and `xdg_wm_base`. Repeat `--require NAME[:VERSION]` to add
requirements. The highest requested version wins.

`OK` means the interface meets the requirement. `INFO` marks an absent
optional interface. `FAIL` marks a missing or outdated requirement.
By default the seat, clipboard manager, viewporter and fractional scale
manager are optional. An advertised seat alone cannot prove a keyboard works.

## Run

```sh
wayprism run --headless --timeout 10 -- foot -c /dev/null -S -H /usr/bin/true
wayprism --backend weston --weston-size 800x480 --json -- ./my-app
```

The verb `run` is optional. Put the executable and its arguments after
`--`. Use a foreground process that opens its own connection. The probe
stops that process after the callback, an error or the deadline.

`--timeout` accepts fractional seconds greater than zero and at most 60.
The default is 5. Startup and connection have their own waits, so budget
more than this for the whole command. `--json` writes one report to stdout.
Run `wayprism --help`, `wayprism doctor --help` or `wayprism ci --help`
for the local command syntax.
