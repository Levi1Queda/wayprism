# How the proxy works

[Overview](../../README.md) · [Source](../../wayprism) · [Security](../../SECURITY.md)

1. `display` selects the current session or creates a temporary runtime
   for a private compositor. Private displays clear inherited display
   and session bus variables. Doctor queries the registry through a sync
   barrier, tracking removals, without binding input or launching a test app.
2. For a client run, `observe` connects to the compositor and gives the
   child one end of a Unix socket pair through `WAYLAND_SOCKET`.
3. `relay` watches both directions. `Stream` handles split and coalesced
   messages. `forward` relays file descriptors once even on a short write,
   then closes the local copies. It never maps SHM pixels.
4. `FirstWindow` associates the first XDG toplevel with its `wl_surface`.
   It tracks configure serials, pending buffers, the last logical geometry
   and callbacks for the first buffer commit. A registry sync callback
   cannot satisfy this check. If the app replaces its role before mapping,
   the same surface needs a fresh configure and ACK. A different surface
   cannot take its place.
5. The runner briefly waits for a natural exit, stops the direct child
   and cleans up its private compositor and runtime directory.

When `--sandbox` is selected, Bubblewrap starts a supervisor in the
client namespaces. Its separate pipe distinguishes startup errors from
the client's own exit status. Only the private Wayland connection is
passed through to the client. See the [isolation policy](../../SECURITY.md).

## Interpretation limits

The compositor sees the proxy's credentials. Timing may change. A trace
contains up to 256 selected milestones. Exceeding the limit returns a runner
error. A callback confirms a server event on this connection. It cannot
certify pixel values, physical scanout, input, later frames or clean shutdown.

The pilot covers one connection, one XDG toplevel and an SHM buffer.
GPU buffers, multi-connection apps and launchers that forward to a running
instance are outside that scope. For an example of a false negative caught
with real software, read the [FFplay case](CASES.md).
