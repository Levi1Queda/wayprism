# Security

The current beta is intended for trusted applications and compositors on
Linux. Run tests as an unprivileged user with a disposable profile.

- A private display isolates Wayland traffic from the desktop. The child
  still inherits environment variables, file permissions and network access.
  Use an isolated runner without secrets for third-party code.
- CI and live Report set fresh HOME, XDG and temporary directories per
  backend unless you choose `--inherit-profile`. The working directory is
  shared. Regular run keeps the caller's profile. Explicit paths can bypass
  profile separation. Review the public label passed to Report with `--app`.
- The proxy forwards file descriptors and changes the peer credentials seen
  by the compositor. Do not use it for access-control decisions.
- WayPrism stops the direct child. Helpers and detached processes can survive.
  Never run a probe against an instance with unsaved work.
- Reports include interface versions, sizes, object IDs and exit information.
  They omit titles, buffer contents, raw protocol error text and app output.
  Review files before sharing. Avoid posting raw WAYLAND_DEBUG logs.

## Reporting a concern

Use GitHub's **Report a vulnerability** option under Security when available.
If it is unavailable, request a private contact from the maintainer without
posting technical details. Do not attach sensitive evidence to a public issue.
Include the version, affected command and a minimal reproducer in the private
report. Remove credentials, personal paths and unrelated traces.
