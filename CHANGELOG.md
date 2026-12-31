# WayPrism release notes

## 0.1.0-beta.6 · preview

- Open the standalone [Portuguese guide](WayPrism.html) from a checkout.
  Browse all ten commands, inspect 156 saved runs and open compatible
  Weston captures directly in the integrated Replay editor.
- Calculate the extra width and height for a recorded Weston rejection
  with `fit`. Use `--verify` to replay both sizes. Report distinguishes
  offline estimates from verified comparisons.
- Inspect original Wayland events in the [offline editor](tools/replay.html).
  Open CI results, switch between three recorded failures, adjust both axes
  and copy a single replay or a paired verification command.

## 0.1.0-beta.5 · public beta

- Compare traces offline, minimize size-related requests in a reproduced
  protocol rejection and edit the target height in a standalone HTML page.
- Check frame callbacks before and after virtual output removal at different
  scales on private Sway. See the [lab guide](docs/en/LAB.md).

## 0.1.0-beta.4 · preview

- Save a supported first-window trace with `record`. Rebuild its XDG/SHM
  requests on private Cage, Weston or Sway with `replay`.
- Compare recorded and observed outcomes with `--expect-match` and JSON.
  Report now labels synthetic replays.
- Include a portable [one-pixel case](docs/en/REPLAY.md) and an optional
  survey of previously recorded app runs.

## 0.1.0-beta.3 · public beta

- Add private Sway to run, Doctor, CI and Report. Select all three
  compositors with `--backend all` in CI and live Report.
- Add opt-in client isolation via `--sandbox`. No unsandboxed fallback.
  See the [security policy](SECURITY.md) before running a client.
- Include the client sandbox state in format 1 JSON and Markdown.

## 0.1.0-beta.2 · preview

- Generate a local Markdown report from run, Doctor or CI JSON, or test
  both compositors directly with `wayprism report -- ./my-app`.
- CI and live Report now start with a fresh temporary profile per backend.
  Pass `--inherit-profile` to reuse the caller's settings.
- Format 1 adds optional mode, tool version, Python version, timeout and
  client profile fields. Existing beta.1 JSON remains readable.

## 0.1.0-beta.1 · preview

- Trace the first XDG/SHM window of an existing application, including
  configure, ACK, buffer commit and matching frame callback.
- Inspect advertised interface versions with Doctor. Compare Cage and
  Weston in CI with one JSON report and an aggregate exit status.
- Recognize pre-buffer role replacement on the same surface, observed
  with FFplay. Compare fullscreen limits with the final logical geometry.
- Install locally without root. English and Portuguese documentation
  include [nine real applications](docs/en/CASES.md).

This preview stops the client it starts. It does not certify GPU buffers,
pixel contents, physical presentation or complete application behavior.
