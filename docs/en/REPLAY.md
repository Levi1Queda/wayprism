# Replay a first-window failure

[Overview](../../README.md) · [Português](../REPLAY.md) · [Example report](../evidence/replay-qt5ct.md)

Replay reads the recorded first-window sequence and sends a reduced set
of real requests to a fresh private compositor. You need the CLI and the
target compositor. You can leave the original application on the machine
that made the recording.

## Try the one-pixel case without installing qt5ct

With Weston headless, Pixman and kiosk shell available, run

```sh
./wayprism replay tests/fixtures/qt5ct-625.json --expect-match
./wayprism replay tests/fixtures/qt5ct-625.json --weston-size 800x626
```

In this [recording](../../tests/fixtures/qt5ct-625.json) from Fedora 45,
qt5ct 1.9 submitted 800 × 626 geometry to an 800 × 625 fullscreen output.
The first command prints **FAIL + MATCH** when Weston rejects it again
with `xdg_wm_base` error 4. The second prints **PASS + CHANGED** when
the matching callback arrives. Both commands then exit 0 because only
the first uses `--expect-match`.

## Capture and share

```sh
./wayprism record --backend weston --weston-size 800x625 --sandbox -o case.json -- qt5ct
```

Record launches a disposable client and stops it after the probe.
It defaults to private Cage and a temporary profile. The optional
[client sandbox](../../SECURITY.md) requires Bubblewrap. Use a new file.
Exit 0 saves a successful capture. Exit 1 saves a supported rejection.
Exit 2 means setup failed, the capture was unsupported or the file could
not be created. Use `run --json` to retain diagnostics for other failures.

Review the file before sharing. Replay accepts one format 1 JSON document
up to 1 MiB, including compatible run and CI results. Use `-` for stdin.
Select one recorded row with `--source` when the input has multiple rows.

```sh
./wayprism replay case.json --backend all --json > comparison.json
./wayprism report --from comparison.json -o issue.md
./wayprism replay ci.json --source weston --backend sway
```

The first command can exit 1 and still produce a valid comparison.
The default target is the recorded backend, with Cage used for session
captures. The Weston output defaults to its recorded dimensions when
available. Only Weston honors `--weston-size`. Set `--timeout` to adjust
the five-second replay deadline.

- `ok` reports window success. A failed window normally returns 1.
- `matched` compares status, finding and any server error interface and
  code. Use `--expect-match` to return 0 for a matching outcome on all
  targets and 1 for any change. See `runs[].replay` for individual results.
- Invalid input or a runner error returns 2. A disconnect or timeout
  cannot match a recorded protocol rejection.

## Fidelity and limits

The synthetic client binds fresh objects, waits for a new configure and
uses its serial if the original acknowledged one. It rebuilds the final XDG
role on the first surface, minimum sizes, logical dimensions, frame requests
and the last attachment with a zero-filled XRGB8888 SHM buffer.
Supported outcomes are a callback, missing ACK (xdg_surface error 3)
and invalid surface state (xdg_wm_base error 4). A matching error
does not establish the root cause or verify a fix in the original app.

The file contains selected metadata. It omits command lines, titles,
input, file descriptors and pixels. The replay does not reconstruct timing,
offsets, scaling, GPU contents, multiple configures, other protocol extensions
or later interactions. It runs inside WayPrism and only uses private displays.
Do not treat a recording as trusted just because it is JSON.

## Local evidence

Run `python3 -I tests/replay_survey.py` with all three backends to check
the [original survey](../evidence/apps.jsonl) and [sandbox survey](../evidence/sandbox-apps.jsonl).
On Fedora 45 we matched 113 successful callbacks and 24 geometry rejections.
Ten foot runs exited before creating a window and were counted separately.
The independent C regression covers the missing ACK case too.
