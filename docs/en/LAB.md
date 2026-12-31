# Compare, reduce and test a display change

[Overview](../../README.md) · [Replay](REPLAY.md) · [Português](../LAB.md)

## Find the extra space

```sh
casefile=tests/fixtures/qt5ct-625.json
./wayprism fit "$casefile"
./wayprism fit "$casefile" --verify --json > fit.json
./wayprism report --from fit.json
```

The first command works offline. It adds one unit of height to the 800 × 625
output for a window measuring 800 × 626. Fit compares the last explicit
logical geometry of the final XDG role with the acknowledged fullscreen
configure. It preserves spare space on each axis. SHM pixels can include
scale or decoration effects and are excluded from the calculation.

Supply a [replayable](REPLAY.md) recording or CI JSON with one Weston result
up to 1 MiB. Use `-` for stdin. Fit requires a fullscreen geometry rejection
with `xdg_wm_base` error 4 and a configure matching the output dimensions.

Add `--verify` to run two private Weston displays. Verification requires
the original rejection followed by a frame callback at the adjusted size,
with the expected fullscreen configure and the same synthetic client requests.
A real app may choose a different geometry in response to the new configure.
Exit 0 means a successful estimate or, with `--verify`, a confirmed adjustment.
Exit 1 means the expected pair was unconfirmed. Invalid input and runner
errors such as missing Weston return 2.

## Edit a case offline

Open the [Portuguese editor](../../tools/replay.html) locally. Choose qt5ct,
GNOME Calculator or System Monitor, or open a single recording or CI JSON
with a fullscreen Weston window, explicit geometry and a matching ACK.
Expand **Eventos da gravação** to inspect the original events. The illustration
exaggerates small overruns to keep them visible.

Adjust either axis or select **Ajustar para 800 × 626** in the initial
example. Check **Comparar o original com o ajuste automático** for the
paired verification command. Editing a dimension switches back to a single
replay. Save `case.json` beside WayPrism and run the copied command there.
The file preserves the original Weston row including extra fields. Review
before sharing. The browser only estimates fit.

## Diff

```sh
casefile=tests/fixtures/qt5ct-625.json
./wayprism replay "$casefile" --expect-match --json > before.json
./wayprism replay "$casefile" --weston-size 800x626 --json > after.json
./wayprism diff before.json after.json
```

Step 5 changes the configure height. Diff compares events by position,
normalizes IDs and serials by first appearance, and shows the first
divergence plus changes in outcome, output, SHM and lab samples.
Use `--source weston` for multi-backend files and `--json` for automation.
Exit 0 means equivalent, 1 means different even if improved, 2 means invalid.

## Minimize a rejection

```sh
./wayprism minimize tests/fixtures/qt5ct-625.json -o reduced.json
./wayprism replay reduced.json --expect-match
```

Minimize reruns the baseline on a private compositor, tries dropping minimum
size and geometry requests one at a time in reverse order and verifies the
result again. Only changes preserving the finding, error interface and code
are retained. It removes the minimum size request in this case. It accepts
up to 64 stages and makes no global minimality guarantee. A fresh output file
holds the verified synthetic result. Exit 1 means the rejection could not be
reproduced. Invalid input, setup or write errors return 2.

## Output migration

```sh
./wayprism lab --sandbox --json -- /usr/bin/foot -c /dev/null -S -H /usr/bin/true > lab.json
./wayprism report --from lab.json
```

Lab starts private Sway with two virtual outputs at 100% and 125%.
After an SHM callback and surface entry on the first, it uses swaymsg on
the private IPC socket to disable HEADLESS-1. It requires a new SHM commit
and callback at the second density and entry on HEADLESS-2. Dimensions
must match viewport destination times preferred scale within one pixel
per axis. The JSON `samples` use scale units of 1/120. A transient old-size
buffer does not suffice. A timeout may indicate a missing protocol or redraw.

Use a disposable client supporting wl_output names, fractional scaling and
viewport destination. The app is stopped after testing. This checks a virtual
output transition, not physical suspend, GPU output or pixels. The [nine local
runs](../evidence/lab.jsonl) cover foot, GNOME Calculator and qt6ct on
Sway 1.12. Lab output works with Report and Diff. Replay still targets
single-window startup.
