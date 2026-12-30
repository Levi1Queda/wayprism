# Compare two compositors in CI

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
fi
exit "$rc"
```

For a single run use `./wayprism ci --backend cage -- ./my-app`.
For a resolution comparison, select Weston twice with different
`--weston-size` values. Prepare equivalent application profiles for each
run. The two displays are isolated but the client inherits your environment.
The [Writer case](CASES.md) illustrates why a shared profile can be misleading.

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

- `backend` is `session`, `cage` or `weston`. Weston adds `output`.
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
