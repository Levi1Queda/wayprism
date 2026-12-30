# Where did the window stop?

[Overview](../../README.md) · [CLI](CLI.md) · [JSON](CI.md)

Start with `status`, then read `last_stage` and the preceding `trace`.
A buffer commit tells you the client queued a request. It cannot tell you
whether the compositor accepted it. Look for a matching callback or a
server error on the relevant object.

## The same last step can have different causes

**Missing ACK.** When `configure` is followed by `commit.buffer` without
an intervening `ack_configure`, check whether the client acknowledged the
serial for that role. The independent test gets `xdg_surface` error 3,
`unconfigured_buffer`, on Weston. Run it with

```sh
python3 -I tests/test_wayprism.py Integration.test_missing_ack
```

The test passes when the expected rejection occurs. If the finding is
`unknown_configure_serial`, compare the serial against the current role's
configure events. For `commit_before_configure`, check the initial empty
commit and wait for configuration before submitting a buffer.

**Fullscreen geometry.** On Fedora 45, GNOME Calculator 51.1 acknowledged
the correct serial but requested a height of 616 on a 360-high output.
Weston rejected the commit with `xdg_wm_base` error 4,
`invalid_surface_state`. The fullscreen flag and final geometry before
commit explain the more specific finding `geometry_exceeds_fullscreen`.

```sh
export GDK_BACKEND=wayland GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory
wayprism ci --weston-size 640x360 -- gnome-calculator
wayprism ci --weston-size 640x720 -- gnome-calculator
```

Run separately. The first can exit 1. At 720 the same binary got the
callback on both displays. Check minimum size and layout on the smallest
supported output. Compare logical geometry with the acknowledged configure.
Buffer pixels can differ due to decorations or scaling.

## No explicit protocol error

- **Empty trace or registry only.** Check whether the launcher delegates
  to another process. Confirm the toolkit selected Wayland. Try Doctor
  with `--require wl_seat` if the client needs input.
- **timeout.** Try a longer deadline once. A client may legally omit a
  callback (`no_frame_request`). For `unsupported_buffer`, try software
  rendering and confirm the app uses SHM.
- **client_closed, window_closed, disconnect.** The client connection
  closed, the window was released or the transport failed. The cause
  remains open.
- **client_error, crash.** Check `app_exit`. A negative value denotes a
  signal. Run the app separately with a clean profile to see its own logs.
- **invalid_sequence.** The callback arrived but a finding remains.
  Inspect the ordered trace.
- **runner_error.** Check the executable, socket and headless components
  before drawing conclusions about the application.

For a useful bug report, reproduce once without the proxy and compare the
outcomes. Review all attached evidence for private information.
