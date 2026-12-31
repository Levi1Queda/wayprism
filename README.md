![WayPrism — Find out why a Wayland window failed to open](assets/wayprism.png)

**0.1.0-beta.6** · Linux · Python 3.9+ · [Português](README.pt-BR.md)

WayPrism follows an app's first Wayland window from configuration to the
first frame callback. Run an existing executable, compare it on Cage, Weston
and Sway, and get a trace you can read in a terminal or save as JSON.
No app changes, Blood compiler or Python packages required.

## Explore the full workflow

- [Doctor and Run](docs/en/CLI.md) check display requirements and trace the first frame callback.
- [CI](docs/en/CI.md) compares Cage, Weston and Sway with fresh profiles and optional Bubblewrap isolation.
- [Record and Replay](docs/en/REPLAY.md) capture the first commit and reproduce it without the original app.
- [Fit, Diff and Minimize](docs/en/LAB.md) calculate missing space, locate the first change and reduce a rejection.
- [Lab](docs/en/LAB.md) checks redraws after moving from 100% to 125% on private Sway outputs.
- [Report](docs/en/CI.md) turns saved or live results into Markdown.

[Download the interactive guide in Portuguese](https://github.com/Levi1Queda/wayprism/raw/refs/heads/main/WayPrism.html)
or open [WayPrism.html](WayPrism.html) locally in your browser. Explore all
ten commands, filter 156 recorded runs across nine apps and open compatible
captures in the Replay editor. The guide works offline.

![WayPrism compares Cage, Weston and Sway and shows the change from 100% to 125% display scale](assets/panorama.png)

To rebuild the guide as `WayPrism-local.html`, run this from the project root.

```sh
python3 -I tools/panorama.py
```

## A window that missed by one pixel

On Fedora 45, qt5ct asked for a window 626 pixels tall. Weston offered
625 in fullscreen mode and rejected the commit. With one more pixel of
height, the same binary received its frame callback.

![Animated terminal summary of real qt5ct runs. Cage passed both. Weston rejected 800×625 and passed 800×626.](assets/first-window.gif)

[Reproduce the test](docs/en/CASES.md) · [Inspect 123 recorded runs](docs/evidence/apps.jsonl)

## Try it locally

**Use a disposable instance of a trusted app.** WayPrism stops the process
it starts. A private display still allows the app to access files and the network.

From an unpacked checkout, with Cage and the foot terminal on your PATH, run

```sh
./wayprism doctor --headless --require wl_seat
./wayprism --headless -- foot -c /dev/null -S -H /usr/bin/true
```

Look for `ready` and then `frame.done`. The first checks advertised interfaces.
The second confirms the compositor sent the matching callback. Pixel contents
and physical presentation are outside this check.

## Install for your user

```sh
./install.sh
"$HOME/.local/bin/wayprism" --version
```

Installation is optional. The script refuses to overwrite existing files.
See [setup and removal](docs/en/CLI.md) for custom locations and upgrades.

## Check your own app

```sh
wayprism doctor
wayprism -- ./my-app
wayprism ci --json -- ./my-app > first-window.json
```

The first two commands use the selected display. CI starts two private
compositors and runs the app once on each. Use `--backend cage` or
`--backend weston` to run just one. For CI you need the selected compositors
with their headless backends, Pixman and, for Weston, kiosk shell.

**Scope** — one connection, the first XDG toplevel, a shared-memory buffer
and a client that honors `WAYLAND_SOCKET`. GPU buffers, existing instances
and applications that delegate startup may give inconclusive results.

## Three compositors with client isolation

```sh
wayprism ci --backend all --sandbox -- ./my-app
```

This adds Sway to the default Cage and Weston pair. Cage and Sway share
wlroots. Sway runs with a minimal private configuration and Xwayland disabled.
Use `wayprism doctor --backend sway` to check advertised interfaces.

The optional [Bubblewrap mode](SECURITY.md) hides the caller's home and project,
uses a clean environment and isolates the client's network. If setup fails,
the command exits 2 without running the client outside the sandbox. The proxy
and compositor remain on the host. See [a real comparison](docs/evidence/qt5ct-sandbox.md).

## Replay without the app

```sh
./wayprism replay tests/fixtures/qt5ct-625.json --expect-match
./wayprism replay tests/fixtures/qt5ct-625.json --weston-size 800x626
```

The first run reproduces the rejection on Weston. The second gives the
window one extra pixel. [Record your own case](docs/en/REPLAY.md) or
[compare three compositors](docs/evidence/replay-qt5ct.md). Replay rebuilds
the first XDG/SHM commit with blank pixels.

## Investigate a regression

- `./wayprism fit tests/fixtures/qt5ct-625.json` calculates the extra space offline.
  Add `--verify` to replay both sizes on private Weston displays.
- Try three real cases or your own CI JSON in the [offline editor](tools/replay.html).
  Adjust both dimensions and inspect the recorded Wayland events.
- `./wayprism diff before.json after.json` finds the first change.
- `./wayprism minimize case.json -o reduced.json` removes redundant size requests.
- `./wayprism lab --sandbox -- ./my-app` tests a 100% to 125% output change in Sway.

[Commands and limits](docs/en/LAB.md) · [Recorded tests](docs/evidence/lab.jsonl)

## WayPrism Report

```sh
wayprism report --from first-window.json -o issue.md
wayprism report --app "qt5ct 1.9" --weston-size 800x625 -- qt5ct
```

The first command formats a saved result offline. The second tests a new
process on each compositor. [Read a sample report](docs/evidence/qt5ct-report.md).
Review it before sharing. CI and live Report use a fresh temporary home
per compositor. Without `--sandbox` they still share your permissions, working directory and
network. See [profile options and exit codes](docs/en/CI.md).

## Guides

- [Run a client and check requirements](docs/en/CLI.md)
- [Automate a comparison and parse JSON](docs/en/CI.md)
- [Diagnose a failure](docs/en/DIAGNOSIS.md)
- [Read the nine-app study](docs/en/CASES.md)
- [Understand the proxy](docs/en/DESIGN.md)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Release notes](CHANGELOG.md) · [Apache 2.0](LICENSE) · [Attribution](NOTICE)
