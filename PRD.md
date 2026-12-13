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

## 8. Open question: showing the Craft app GUI in a demo

Today a Hands-in demo brings the app window to the front while the CLI does the work. Showing
the app's own GUI performing the steps ("full stepper") has three candidate routes:

1. **In-app control port.** Some apps already expose one (OrganCraft's MCP can attach to the open
   window with `--connect PORT`). Cheapest and most reliable, but each app must support it.
2. **UI Automation (pywinauto).** Works only if the app exposes an accessibility tree. egui apps
   can (through AccessKit) but this must be tested per app; canvas-drawn controls without labels
   cannot be targeted reliably. Fragile across updates.
3. **Screenshots plus computer use.** Works on any window, slower and less deterministic.

Decision rule: run a one-hour spike with route 2 on one running Craft app (list the window's
element tree). If it exposes named controls, build on it; otherwise prefer route 1 and ask the
app makers for control ports.

## 9. Success criteria

- A new user can run a first demo within five minutes of installing, without reading source.
- No demo reports success when an engine step failed.
- The full test suite passes with no hardcoded machine paths.
