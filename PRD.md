# craftapp-demobench-mcp - Product Requirements

> **Disclaimer (read first).** This project is not for piracy, for breaking DRM, or for pulling
> metadata from (very) grey sources. It contains no torrenting or piracy-site advice and will not
> be extended with any. Demos use fixtures built per run, never a user's protected media.

Status: living document, 2026-12-13. Realistic timelines assume AI-assisted development (days,
not weeks).

## 1. What it is, in two sentences

A control panel (web page plus MCP server) that runs scripted demos of the Craft desktop apps
installed on the user's computer, streams every step while it runs, and keeps the resulting
files. Every demo drives the app's own command-line engine, so results are real, measured and
reproducible, never mocked.

## 2. Who it is for

- **A curious person** who wants to see what a Craft app can do before relying on it: press run,
  watch, open the files.
- **The maintainer and other makers** who need a regression bench: does the app still do what
  its demo claims after an update?
- **AI clients** (Claude and others) that need a safe, typed way to run the apps through one
  `craft` tool.

## 3. Naming

craftapp-demobench-mcp: a bench that runs demos of Craft apps. Follows the fleet convention of
ending a Python MCP server with a webapp in `-mcp`. Formerly democraft-mcp. The Python module
(`democraft_mcp`), the `DEMOCRAFT_*` environment variables and the `democraft://` resource URI
keep their old names so existing configs do not break.

## 4. Scope

In scope:
- A registry of Craft apps (core ArtCraft and community members) with their demos.
- Running a demo end to end through the app's CLI, with live step streaming, a run folder, a
  manifest and the engine log.
- A Depot page listing every run, failures included.
- Hands-in replay (play, pause, speed) for demos worth watching.
- An engine drift guard: when an installed app's command catalogue changes, flag it until the
  demos have been re-run and the new baseline accepted.
- An MCP server exposing the same operations.

Out of scope:
- Shipping or installing the Craft apps themselves.
- Faking output. A missing app reports itself missing; a failed step shows its return code and
  stderr.
- Editing the user's own Craft documents.

## 5. Principles

1. **Measure, do not assert.** A demo reads numbers from the files it produced (sample peak from
   a WAV, deviation in cents from a tuning table), not from a success flag.
2. **Honest failure.** A step that fails is shown as failed. Demos are allowed to be red.
3. **No machine-specific paths.** Sibling repos are found through `DEMOCRAFT_REPOS` or the folder
   that holds this checkout.
4. **Local first.** AI steps use Ollama; if it is down, the CLI half still runs and the AI step
   is marked skipped.

## 6. Current state (2026-12-13)

- About 40 apps registered, of which 33 installed on the maintainer's machine; about 120 demos
  defined, 64 live.
- Community members with demos that measure real output: DJCraft, SynthCraft, OrganCraft,
  GameCraft, SolidCraft, SplatCraft.
- Known weak spots:
  - Several older demos still report success while a CLI step printed an engine error (design
    fleet poster, robot kinematics, money Stripe reconcile). These should fail.
  - Two money tests fail because MoneyCraft's portfolio now returns no positions.
  - Drift flags remain on apps whose demos are all AI-driven or errored (CAD accepted; effect,
    material, light, design, robot not yet).
  - Several apps are grouped under "Storytold ArtCraft" although they are the maintainer's own
    crafts.
  - Some apps show version "?" because their binary does not report one.

## 7. Roadmap

| Item | Size | Notes |
|---|---|---|
| Make demo success strict: any engine error in a step fails the demo | 1 day | Fixes the weak spots above |
| Regroup the maintainer's own crafts as community members, add a version probe fallback | 1 day | Registry data only |
| Re-run and accept drift for the remaining apps | 1 day | Needs AI model for some demos |
| Spike: drive a Craft app's window (see section 8) | 2 days | Decide the approach before building a stepper |
| Hands-in "stepper" UX over real window actions | 4 to 6 days | Only after the spike succeeds |

## 8. Showing the Craft app GUI in a demo

Today a Hands-in demo brings the app window to the front while the CLI does the work. Showing
the app's own GUI performing the steps ("full stepper") has three candidate routes:

1. **In-app control port.** The running app listens on 127.0.0.1 and takes one JSON line per
   command, answering with one JSON line. OrganCraft does this (`--control PORT`, and its MCP
   attaches with `--connect PORT`). Commands run through the same code path as the person's
   clicks, so it is deterministic and survives UI changes. Each app must implement it. A source
   scan (2026-12-13) found control-port style listeners in about 21 repos (aicraft, appcraft,
   codercraft, craft-deck, databasecraft, devcraft, djcraft, gamecraft, giscraft, makercraft,
   modcraft, moneycraft, organcraft, robotcraft, smbcraft, speechcraft, tethercraft,
   travelcraft, vmcraft, writercraft); the scan is a text match, so each still needs a real check.
2. **UI Automation (pywinauto).** Works if the app exposes an accessibility tree.
3. **Screenshots plus computer use.** Works on any window, slower and less deterministic.

### Spike result (2026-12-13, DevCraft)

Route 2 works. On a running DevCraft window UIA exposed 313 elements (263 named): 34 buttons,
4 edit fields, 1 combo box, 16 hyperlinks and the menu bar. Invoking the Dark/Light button
toggled the theme and invoking it again restored it. Findings that shape the build:

- `automation_id` is empty everywhere, so controls are found by visible text. Labels mix German
  and English, so lookups must tolerate both.
- The window must not be minimized; egui does not redraw while minimized.
- Not every control offers an invoke pattern (27 of 34 buttons did).
- AccessKit comes with eframe's default features: 91 of 101 eframe repos compile it in. Ten do
  not, because they set `default-features = false` without the `accesskit` feature: craft-showcase,
  djcraft, lifeboatcraft, magpiecraft, makercraft, modcraft, patterncraft, sportscraft,
  travelcraft, writercraft. A Cargo.lock scan shows what is compiled in, not what is installed.

Decision: use route 2 as the generic GUI stepper and route 1 where an app has a control port.
Enable `accesskit` in the ten apps above before they are offered a GUI demo.

### Built (2026-12-14): the stepper and the DevCraft tour

`gui_stepper.py` plus the DevCraft `gui-tour` demo (23 steps, screenshots, step table in
`gui-report.md`). It needs automation ids, which `craft_biz_ui::a11y` now provides to every
suite app. Lessons that any further app will meet again:

- egui tabs expose only the UIA Toggle pattern, not Invoke or Selection, so tabs are switched
  with `Toggle()` and read back through the toggle state. Buttons offer Invoke.
- Never call attributes on pywinauto's lazy window specification in a loop: each call searches
  for the window again (about 2.4 s). Resolve once to a wrapper and use native `FindFirst` for
  lookups (about 0.1 s). This took the tour from 164 s to 32 s.
- egui applies a typed edit on its next frame, so read back by polling, not at once.
- A window larger than the screen clips every screenshot: maximize the instance first.
- A fresh profile shows a first-run welcome dialog over the window. It has no id yet, so the
  tour dismisses it by its text (the one fallback use in the tour).
- The light/dark button changes its label, but a skin can keep the window dark either way, so
  the tour checks the control state, not the picture.

Not done: the tour covers DevCraft only; buttons inside most views have no ids; the other nine
apps with AccessKit off cannot be driven; no demo uses a control port yet.

## 9. Success criteria

- A new user can run a first demo within five minutes of installing, without reading source.
- No demo reports success when an engine step failed.
- The full test suite passes with no hardcoded machine paths.
