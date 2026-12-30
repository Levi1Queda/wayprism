# One pixel can decide whether a window opens

[Overview](../../README.md) · [Raw JSONL](../evidence/apps.jsonl) · [Português](../APPS.md)

On Fedora 45, qt5ct requested a height of 626. At 800 × 625 Weston
rejected the first fullscreen commit with error 4. At 800 × 626 it
returned the requested callback. The client acknowledged both configures.

## Reproduce the comparison

With qt5ct, Weston, Pixman and kiosk shell available, run from the checkout

```sh
python3 -I tests/apps.py --app qt5ct --backend weston --limits > qt5ct.jsonl
```

The survey creates a fresh temporary profile per attempt. Expect exit 1
when any size fails. The [animated summary](../../assets/first-window.gif)
also shows Cage as a control. These are the two commands it illustrates,
with the Wayland Qt plugin and software rendering selected.

```sh
export QT_QPA_PLATFORM=wayland QT_WAYLAND_CLIENT_BUFFER_INTEGRATION=shm
wayprism ci --weston-size 800x625 -- qt5ct
wayprism ci --weston-size 800x626 -- qt5ct
```

## Nine real applications

We repeated 41 local scenarios three times each. Outcomes agreed across
all three attempts. The 123 runs included 90 matching callbacks, 24 geometry
rejections and 9 early foot exits. We deliberately tested failure boundaries.
These counts cannot estimate production failure rates.

- GNOME Calculator 51.1 failed at 800 × 615 and passed at 800 × 616.
  GNOME System Monitor 51.1 failed at 800 × 479 and passed at 800 × 480.
  The same boundaries and the qt5ct 1.9 pair were checked without the proxy.
  Font, theme and application versions can shift these limits.
- qt6ct 0.11 revised its geometry before commit and passed at 640 × 360.
  Checking its earlier size alone would have produced a false alarm.
- foot 1.28.0 reached the callback on Cage. It exited 230 on seatless
  Weston. A direct run reported no seats. Compare Doctor on
  [Cage](../evidence/cage-doctor.json) and [Weston](../evidence/weston-doctor.json).
- FFplay 9.0.3 recreated the role on the same surface before its first
  buffer under Cage. After correcting the observer, all four cases passed.
  On Weston a 640 × 480 buffer was valid with 640 × 360 logical geometry.
- Thunar 4.20.10, pavucontrol 6.2 and LibreOffice Writer 26.8.4.1 passed
  all four configurations. Writer used GTK 3 with a separately initialized
  profile for each run. With a fresh empty profile, direct soffice.bin
  sometimes exits during initialization. Sharing a profile between tests
  can make startup order look like a compositor difference.

## Repeat the survey

```sh
python3 -I tests/apps.py --small --limits --repeat 3 > apps.jsonl
```

The [script](../../tests/apps.py) assumes Fedora executable paths.
Select installed apps with repeated `--app` options. The four common
cases are Cage and Weston at 1280 × 720 plus Weston at 800 × 480 and
640 × 360. Five additional sizes test specific boundaries. FFplay uses a
synthetic video and pavucontrol runs without an audio server. Only the first
window is tested. Use the deterministic suite for a release gate.

The recorded runs used Fedora 45 x86-64, Cage 0.3.1, Weston 15.0.2,
libwayland 1.26.0, GTK 3.24.52 and 4.24.2, Qt 5.15.18 and 6.12.1,
sdl2-compat 2.32.76 and SDL 3.4.22.

## Beta 3 · Sway and isolated clients

The [separate sandbox survey](../evidence/sandbox-apps.jsonl) ran eight
applications once each on Cage 0.3.1, Weston 15.0.2 and Sway 1.12 under
Fedora 45 with Bubblewrap 0.13.1. Cage and Sway both use wlroots 0.20.2.
Run `python3 -I tests/apps.py --backend all --sandbox` to repeat it.

All 24 launches reported active isolation. Eight clients reached their
callback on Cage, eight on Sway and seven on Weston. The foot terminal
exited 230 on seatless Weston, so the survey exited 1. The pavucontrol case
checks only the window without host audio. The isolated survey excludes
Writer because its test requires external profile preparation.

A [separate qt5ct comparison](../evidence/qt5ct-sandbox.md) reproduced
the height issue only on Weston at 800 × 625. At 800 × 626 all three passed.
Cage and Sway kept their original output sizes.
