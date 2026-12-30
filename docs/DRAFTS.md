# Maintainer notes · Unsent drafts

## qt5ct · First fullscreen commit exceeds the configured height by one pixel

On Fedora 45 x86-64 with qt5ct 1.9, Qt Wayland 5.15.18 and Weston 15.0.2
using kiosk shell and Pixman, I get a reproducible disconnect at 800 × 625.
At 800 × 626 the first frame callback arrives. Both outcomes repeated
three times with fresh profiles and also occurred without the relay.

At the smaller size qt5ct advertises a 466 × 626 minimum. It acknowledges
the 800 × 625 fullscreen configure and commits geometry 800 × 626. Weston
reports xdg_wm_base error 4. I expected the geometry to stay within the
fullscreen limit. Could you help identify whether the application or the
Qt Wayland integration should handle that minimum?

## GNOME System Monitor · First fullscreen commit exceeds a 479-unit output

On Fedora 45 x86-64 with System Monitor 51.1, GTK 4.24.2 and Weston 15.0.2
using kiosk shell and Pixman, the first commit fails at 800 × 479.
At 800 × 480 a frame callback arrives. I repeated each size three times
with fresh profiles and confirmed the behavior without the relay.

The client acknowledges the configure, sets a 620 × 480 minimum and sends
800 × 480 geometry for the 800 × 479 fullscreen output. Weston reports
xdg_wm_base error 4. GNOME Calculator 51.1 also showed this behavior at
its own minimum. Would this be better tracked as a GTK issue?

## Reproduction for either draft

In a private Wayland runtime, start Weston with the failing height for
the chosen application. Repeat with the height increased by one. The
example defaults to qt5ct. For System Monitor set app=gnome-system-monitor
and height=479. Adjust heights to the minimum on your system.

```sh
(
  set -eu
  app=qt5ct
  height=625
  unset DISPLAY WAYLAND_DISPLAY WAYLAND_SOCKET DBUS_SESSION_BUS_ADDRESS
  work=$(mktemp -d)
  export HOME="$work" XDG_RUNTIME_DIR="$work" XDG_CONFIG_HOME="$work/config"
  export XDG_CACHE_HOME="$work/cache" XDG_DATA_HOME="$work/data" LANG=C.UTF-8
  export GDK_BACKEND=wayland GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory
  export QT_QPA_PLATFORM=wayland QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=shm
  weston --no-config --backend=headless --renderer=pixman --shell=kiosk-shell.so \
    --width=800 --height="$height" --idle-time=0 --socket=wayland-test &
  pid=$!
  trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true; rm -rf -- "$work"' EXIT
  for attempt in {1..100}; do
    test ! -S "$work/wayland-test" || break
    sleep 0.05
  done
  WAYLAND_DISPLAY=wayland-test WAYLAND_DEBUG=client timeout -k 1 3 "$app"
)
```

The control should stay open until timeout. Check the callback ID requested
by wl_surface.frame against wl_callback.done. Keep raw logs private until
reviewed.
