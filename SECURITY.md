# Security

The current beta is intended for trusted applications and compositors on
Linux. Run tests as an unprivileged user with a disposable profile.

- A private display isolates Wayland traffic from the desktop. Without `--sandbox`, the child
  still inherits environment variables, file permissions and network access.
  Use an isolated runner without secrets for third-party code.
- CI and live Report set fresh HOME, XDG and temporary directories per
  backend unless you choose `--inherit-profile`. The default working directory is
  shared. Regular run keeps the caller's profile. Explicit paths can bypass
  profile separation. Review the public label passed to Report with `--app`.
- The proxy forwards file descriptors and changes the peer credentials seen
  by the compositor. Do not use it for access-control decisions.
- WayPrism stops the direct child. Helpers and detached processes can survive.
  Never run a probe against an instance with unsaved work.
- Reports include interface versions, sizes, object IDs and exit information.
  They omit titles, buffer contents, raw protocol error text and app output.
  Review files before sharing. Avoid posting raw WAYLAND_DEBUG logs.

## Optional client isolation

`--sandbox` requires a trusted [Bubblewrap](https://github.com/containers/bubblewrap)
executable on PATH with `--disable-userns`, unprivileged user namespaces
and `/usr/bin/python3`. An unavailable launcher fails closed. Never weaken
a runner's security policy to make a test pass.

- The client uses separate network, mount, PID, user, IPC and UTS namespaces,
  drops capabilities and cannot create further user namespaces. Its own
  loopback remains available. It gets a minimal environment and a private
  working directory, home and temporary storage.
- System binaries, libraries, fonts and loader cache are readable. The host
  home, project directory, desktop sockets and audio server are not mounted.
  The system tree under `/usr` is read-only with `/usr/local` hidden.
  Other executables are mounted individually at `/app/client`. Adjacent
  assets and scripts passed as arguments may be unavailable. Command arguments
  remain visible to the app. Never pass secrets.
- The host still runs the proxy and private compositor. They exchange file
  descriptors and messages with the app. The kernel is shared and there
  are no dedicated CPU or memory quotas. Use an independent disposable
  runner for hostile code. These checks do not certify containment.

## Replay recordings

Record launches an app on a private display. Use `--sandbox` when appropriate.
Replay runs a synthetic client inside WayPrism. It never launches the captured
app or executes commands from JSON. Captured IDs, opcodes and file descriptors
are never sent verbatim. The input limit is 1 MiB and 256 stages. Dimensions
are bounded to 4096 per axis, with at most one 64 MiB synthetic SHM buffer.
Only private compositors are targeted. They still process real protocol
requests. Use a disposable runner for untrusted recordings.

## Reporting a concern

Use GitHub's **Report a vulnerability** option under Security when available.
If it is unavailable, request a private contact from the maintainer without
posting technical details. Do not attach sensitive evidence to a public issue.
Include the version, affected command and a minimal reproducer in the private
report. Remove credentials, personal paths and unrelated traces.
