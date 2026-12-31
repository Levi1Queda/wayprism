# Wayland window startup — `qt5ct 1.9`

**2 of 3 checks passed.**

Expected a configure acknowledgment and a matching first-frame callback.

## Cage · PASS

Status `complete`

WayPrism 0.1.0-beta.4 · Python 3.15.3

Last observed step `frame.done`

~~~text
registry
toplevel surface=7 xdg_surface=8
set_min_size 466x626
commit.empty
configure 1280x720 serial=2
set_window_geometry 800x626
ack_configure serial=2
frame.request callback=10
attach buffer=12
commit.buffer buffer=12
frame.done callback=10
~~~

SHM buffer 800x626 pixels

Profile `temporary`

Synthetic XDG/SHM replay · changed versus weston

Reproduction template

`wayprism replay case.json --backend cage`

## Weston 800x625 · FAIL

Status `protocol_error`

WayPrism 0.1.0-beta.4 · Python 3.15.3

Last observed step `commit.buffer`

~~~text
registry
toplevel surface=7 xdg_surface=8
set_min_size 466x626
commit.empty
configure 800x625 fullscreen serial=1
set_window_geometry 800x626
ack_configure serial=1
frame.request callback=10
attach buffer=12
commit.buffer buffer=12
~~~

SHM buffer 800x626 pixels

Server error `xdg_wm_base#6` code 4 (`invalid_surface_state`)

WayPrism finding `geometry_exceeds_fullscreen`

Compare the committed geometry with the acknowledged fullscreen limit.

Profile `temporary`

Synthetic XDG/SHM replay · matched versus weston

Reproduction template

`wayprism replay case.json --backend weston --weston-size 800x625`

## Sway · PASS

Status `complete`

WayPrism 0.1.0-beta.4 · Python 3.15.3

Last observed step `frame.done`

~~~text
registry
toplevel surface=7 xdg_surface=8
set_min_size 466x626
commit.empty
configure 0x0 serial=3
set_window_geometry 800x626
ack_configure serial=3
frame.request callback=10
attach buffer=12
commit.buffer buffer=12
frame.done callback=10
~~~

SHM buffer 800x626 pixels

Profile `temporary`

Synthetic XDG/SHM replay · changed versus weston

Reproduction template

`wayprism replay case.json --backend sway`

## Before sharing

Add the app and compositor versions, expected behavior and safe reproduction steps. Check whether the symptom persists without the proxy. A frame callback does not verify pixels.

_Rendered by WayPrism 0.1.0-beta.4. Review before sharing._
