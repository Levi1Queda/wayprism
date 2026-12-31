# Contributing to WayPrism

A useful report explains which window failed, which event came last and
whether the same failure occurs without the proxy. Start with the
[diagnostic guide](docs/en/DIAGNOSIS.md). For sensitive issues, follow
[the security policy](SECURITY.md).

## Run the checks

Use Linux, Python 3.9+, Cage and Weston with headless support, Pixman and
Weston's kiosk shell. Tests also need a C compiler, pkg-config, wayland-scanner,
the Wayland client headers and wayland-protocols XML. The [CI workflow](.github/workflows/ci.yml)
lists packages for disposable Debian and Fedora environments.

```sh
python3 -I tests/test_install.py
python3 -I tests/test_wayprism.py
```

For full coverage include Sway, Bubblewrap and a Linux runner allowing
unprivileged user namespaces. Use `WAYPRISM_TEST_SANDBOX=1 python3 -I tests/test_wayprism.py`
to require sandbox execution locally. The default suite skips namespace
checks when the runner blocks them. Sway tests require Sway on PATH.

The installer test uses a temporary prefix. The integration suite compiles
[an independent C client](tests/client.c) and runs private compositors.
No live session or GPU is required. The [optional survey](docs/en/CASES.md)
also exercises installed applications and intentionally includes negative cases.

## Propose a change

1. Reproduce the symptom with the smallest trusted client. Record the
   compositor, toolkit, resolution, command and exit status.
2. Add a failing case and a valid control. Check the actual object and
   serial instead of hard-coding IDs. Preserve unrelated local changes.
3. Keep the CLI portable with the Python standard library. Document changes
   to observable behavior and the [JSON contract](docs/en/CI.md).
4. Run both suites. Include the results and any untested environments in
   the pull request. Keep raw logs and personal paths out of commits.

Retain [LICENSE](LICENSE), [NOTICE](NOTICE) and applicable attribution.

Set `WAYPRISM_TEST_LAB=1` to include the live two-output regression with
private Sway, swaymsg, Bubblewrap and /usr/bin/foot. It never needs your desktop.
