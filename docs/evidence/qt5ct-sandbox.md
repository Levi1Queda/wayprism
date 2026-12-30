# Wayland window startup — `qt5ct 1.9`

**2 of 3 checks passed.**

Expected a configure acknowledgment and a matching first-frame callback.

## Cage · PASS

Status `complete`

WayPrism 0.1.0-beta.3 · Python 3.15.3

Last observed step `frame.done`

~~~text
registry
toplevel surface=13 xdg_surface=18
set_min_size 466x626
commit.empty
configure 1280x720 serial=2
set_window_geometry 1280x720
ack_configure serial=2
frame.request callback=23
attach buffer=22
commit.buffer buffer=22
frame.done callback=23
~~~

SHM buffer 1280x720 pixels

Profile `temporary`

Client sandbox `active`

Reproduction template

`wayprism ci --backend cage --sandbox -- ./my-app`

## Weston 800x625 · FAIL

Status `protocol_error`

WayPrism 0.1.0-beta.3 · Python 3.15.3

Last observed step `commit.buffer`

~~~text
registry
toplevel surface=7 xdg_surface=13
set_min_size 466x626
commit.empty
configure 800x625 fullscreen serial=1
set_window_geometry 800x626
ack_configure serial=1
frame.request callback=17
attach buffer=16
commit.buffer buffer=16
~~~

SHM buffer 800x626 pixels

Client exit `1`

Server error `xdg_wm_base#12` code 4 (`invalid_surface_state`)

WayPrism finding `geometry_exceeds_fullscreen`

Compare the committed geometry with the acknowledged fullscreen limit.

Profile `temporary`

Client sandbox `active`

Reproduction template

`wayprism ci --backend weston --sandbox --weston-size 800x625 -- ./my-app`

## Sway · PASS

Status `complete`

WayPrism 0.1.0-beta.3 · Python 3.15.3

Last observed step `frame.done`

~~~text
registry
toplevel surface=9 xdg_surface=20
set_min_size 466x626
commit.empty
configure 0x0 serial=3
set_window_geometry 735x626
ack_configure serial=3
frame.request callback=24
attach buffer=23
commit.buffer buffer=23
frame.done callback=24
~~~

SHM buffer 735x626 pixels

Profile `temporary`

Client sandbox `active`

Reproduction template

`wayprism ci --backend sway --sandbox -- ./my-app`

## Before sharing

Add the app and compositor versions, expected behavior and safe reproduction steps. Check whether the symptom persists without the proxy. A frame callback does not verify pixels.

_Rendered by WayPrism 0.1.0-beta.3. Review before sharing._
