# Compare, reduce and test a display change

[Overview](../../README.md) · [Replay](REPLAY.md) · [Português](../LAB.md)

## One pixel

Open the [offline editor](../../tools/replay.html) locally. The Portuguese
interface opens the qt5ct example or an individual Weston recording with
explicit window geometry. **Altura exata** sets the height to fit the window.
Save the unchanged recording as `case.json` beside WayPrism and copy the
generated command. Only the command changes the target height. The diagram
estimates fit. It never executes the program.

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
