# Compare Wayland compositors in CI

[Overview](../../README.md) · [Setup](CLI.md) · [Diagnostics](DIAGNOSIS.md)

On a Linux runner with Cage and Weston, run the same executable on two
fresh displays. Both are attempted even if the first fails. Put the
following in a Bash step after your build. Have your CI retain
`first-window.json` on failure.

```bash
set -eu
rc=0
./wayprism ci --json -- ./my-app > first-window.json || rc=$?
if test -s first-window.json; then
  python3 -I - <<'PY'
import json
with open("first-window.json") as file:
    report = json.load(file)
if report["format"] != 1:
    raise SystemExit("Unknown report format")
for run in report["runs"]:
    print(run["backend"], run["status"], run.get("last_stage"),
          run.get("hint") or run.get("message", ""))
PY
  ./wayprism report --from first-window.json -o issue.md
fi
exit "$rc"
```

For a single run use `./wayprism ci --backend cage -- ./my-app`.
For a resolution comparison, select Weston twice with different
`--weston-size` values.

Use `--backend sway` for Sway alone or `--backend all` for Cage, Weston
and Sway. The default remains Cage and Weston. Each selected backend must
be available. Missing backends return a runner error alongside the other results.

## Profiles and display isolation

CI and live Report use a different temporary HOME, XDG runtime, config,
data, cache, state and temp directories for each compositor. These are
removed at the end. Use `--inherit-profile` to keep the caller's profile
while still using private displays. Regular run keeps the profile unless sandboxed.

This prevents preference leaks between cooperative clients. Without `--sandbox` the current
working directory, other environment variables, OS permissions and network
remain shared. Explicit profile paths can also share state. Use a disposable
runner without secrets for untrusted builds. The GitHub workflow runs each
distribution in a container. The CLI itself does not start a container.

## Optional client sandbox

```sh
wayprism ci --backend all --sandbox -- ./my-app
wayprism report --backend all --sandbox --app qt5ct --weston-size 800x625 -- qt5ct
```

Use a private backend with run, CI or live Report. Doctor starts no
test client. Combining `--sandbox` with `--inherit-profile` is invalid.
The JSON field `sandbox` is absent unless requested. Its value is `active`
after the supervisor confirms launch or `not_started` if setup failed.
An unavailable sandbox returns exit 2 without retrying outside isolation.
Review [requirements and limits](../../SECURITY.md) and the
[three-backend example](../evidence/qt5ct-sandbox.md).

## WayPrism Report

```sh
./wayprism report --from first-window.json -o issue.md
./wayprism report --from docs/evidence/weston-doctor.json
./wayprism report --app "qt5ct 1.9" --weston-size 800x625 -- qt5ct
```

Use `--from FILE` or `--from -` to convert one format 1 JSON document
from run, Doctor or CI, up to 1 MiB. For JSONL, select one line. Conversion
does not execute a client. A successful conversion returns 0 even when the
original probe failed. Keep the original exit code in your job. Without
`--from`, Report runs the CI matrix and propagates its exit code.

Markdown goes to stdout or a new file with `-o`. Use a fresh artifact
directory per job. Existing output files and invalid inputs return 2.
The [sample report](../evidence/qt5ct-report.md) uses a placeholder for
the executable. Report omits command arguments, free-form logs and custom
Doctor interface names. The optional `--app` label is public. Review the
draft and add safe version details. No issue is submitted.

## Exit codes

- **0** — all selected checks passed.
- **1** — an unmet requirement, failed client or inconclusive probe.
- **2** — invalid arguments or a runner error such as a missing compositor.
  This takes precedence over a failure in the other environment.

Syntax errors and interruptions can leave stdout empty. Keep stderr too.

## JSON format 1

Read `format` and `ok` at the root. CI returns a `runs` array even for a
single backend. Run and Doctor return the individual report directly.
Treat unknown fields as extensions. IDs and serials vary across runs.

- `backend` is `session`, `cage`, `sway` or `weston`. Weston adds `output`.
  `status` describes the outcome. See the [diagnostic guide](DIAGNOSIS.md).
- **Doctor** returns `ready` or `requirements_failed`. Each entry in
  `checks` includes `interface`, `required`, `minimum`, `advertised`
  (null if absent), `status` (`ok`, `missing`, `too_old`) and optional
  `impact`. See the [seatless example](../evidence/weston-doctor.json).
- **Client** reports an ordered `trace` and nullable `last_stage`.
  `shm` contains buffer dimensions. `globals` lists selected announcements
  observed through the client's connection. Use Doctor to check requirements.
- **Evidence** includes `protocol_error` if the server supplied one.
  It contains `id`, `code`, a possibly unknown `interface` and sometimes
  `name`. The probe may add its own `finding`, `hint` or `message`.
  Errors before launch may omit the entire trace.
- **Process** information includes `app_exit` if the app terminated
  independently during observation or the brief final wait. Negative values
  indicate signals. Branch on the WayPrism exit code for the job.

The optional [app survey](../../tests/apps.py) writes JSON Lines instead,
one individual report per line with `app` and `attempt`. The repository
[workflow](../../.github/workflows/ci.yml) runs the deterministic tests.

## Replay and Lab

[Replay](REPLAY.md) adds `matched` and per-run `replay` comparisons.
[Lab](LAB.md) returns `samples` with virtual output name, scale in units
of 1/120, SHM size, viewport and callback. `unconfirmed_frames` counts
observed callbacks with a stale scale or unconfirmed size. Diff compares
output names as well as dimensions and scale.

## Fit

[Fit](LAB.md) uses `mode: "fit"` with `original`, `geometry`, `suggested`
and `increase` containing `width` and `height`. Offline, `ok` indicates a
successful calculation and `verified` is null. With `--verify`, `runs` contains
the original and adjusted replays in order. Both `ok` and `verified` indicate
whether the expected pair was confirmed. Successful verification has
`runs[0].ok` false and `runs[1].ok` true. Report accepts both modes.
