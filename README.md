# craftapp-demobench-mcp

<p align="center">
  <a href="https://github.com/casey/just"><img src="https://img.shields.io/badge/just-ready_to_go-7c5cfc?style=flat-square&logo=just&logoColor=white" alt="Just"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"></a>
  <a href="https://biomejs.dev"><img src="https://img.shields.io/badge/Linted_with-Biome-60a5fa?style=flat-square&logo=biome&logoColor=white" alt="Biome"></a>
  <a href="https://github.com/PrefectHQ/fastmcp"><img src="https://img.shields.io/badge/FastMCP-3.4.4%2B-7c5cfc?style=flat-square" alt="FastMCP"></a>
  <a href="https://github.com/sandraschi/craftapp-demobench-mcp/releases"><img src="https://img.shields.io/github/v/release/sandraschi/craftapp-demobench-mcp?include_prereleases&style=flat-square&logo=github" alt="Release"></a>
  <a href="https://github.com/sandraschi/craftapp-demobench-mcp/releases"><img src="https://img.shields.io/badge/packaging-.mcpb-2ea44f?style=flat-square" alt="MCPB"></a>
  <a href="https://getartcraft.com"><img src="https://img.shields.io/badge/Craft_apps-40_listed-f59e0b?style=flat-square" alt="40 Craft apps listed"></a>
</p>

**Run demos of the Craft desktop apps installed on your computer, watch every step happen, and keep the files they make.**

## What is this?

craftapp-demobench-mcp is a control panel for the Craft apps you have installed (CADCraft,
DeckCraft, FilmCraft, SoundCraft and the rest of the family). It is a web page plus an MCP server,
so you can use it by hand or let Claude and other AI clients drive it. Pick an app, press run on
one of its demos, and each step and each file appears as it happens. A demo might build a slide
deck, bounce a melody to audio twice (dry and with reverb), rebuild a 3D bracket in three
variants, or check a DJ key wheel against the textbook rule.

**How it drives the apps.** Through each app's own command-line program (for example
`filmcraft-cli.exe`), the same engine the app's window uses. Nothing is mocked, which is why the
Craft apps do not have to be open and why every result is a real file with the engine's own log
beside it. Except for two demos it does **not** click through an app's window. For the demos on
the Hands-in page it also brings the app's window to the front so you can watch it while the
command line works, but the work itself is done by the CLI. The exceptions are the **GUI tours**
of DevCraft and SMBCraft (need `uv sync --extra gui`): they open the real window and drive it step by step
through Windows UI Automation, with a screenshot per step. Wider GUI coverage is a roadmap item,
see [PRD.md](PRD.md).

**Words used here.**

| Word | Meaning |
|---|---|
| Craft apps, ArtCraft | The family of local desktop apps from <https://getartcraft.com>, each an alternative to an industry tool |
| Community members | Craft apps by other makers, or by this repo's maintainer, that follow the same conventions (headless CLI, JSON command catalogue) |
| Demo | One scripted run of one app that ends in real files you can open |
| Hands-in | The player for demos worth watching: picture and steps side by side, live or played back |
| Wrappee | The installed app a demo drives. If it is not installed, the page shows a MOCK badge and nothing is run |
| Depot | The page that lists every run, including failed ones |


Every demo drives an installed `<App>\<app>-cli.exe`, streams its steps while it runs, and
leaves the artifacts on disk with a manifest and the engine log beside them. No mock pixels,
no progress theatre.

## What this wraps

The **ArtCraft** family: fourteen local creative apps, each a desktop alternative to an
industry standard - CADCraft (AutoCAD), DeckCraft (PowerPoint), DesignCraft (InDesign),
EffectCraft (After Effects), FigCraft (Figma), FilmCraft (Premiere Pro), GridCraft (Excel),
SoundCraft (Ableton Live), WordCraft (Word), PdfCraft (Acrobat Pro), LightCraft
(Lightroom), PhotoCraft (Photoshop), VectorCraft (Illustrator).

Plus **ArtCraft community projects**, built by other makers to the same conventions
(headless CLI, JSON command catalog, MCP server). The first is **SolidCraft** by Tangency Labs,
parametric 3D CAD in the spirit of Autodesk Fusion. The maintainer's own DJCraft, SynthCraft,
OrganCraft and GameCraft are community members too, each with a demo that measures real output.
The registry models them as `family = "community"`.

Nothing is bundled. Install the apps you care about from <https://getartcraft.com>; this repo
is the control surface and the demo bench. What each app is, and where it lives:
[docs/WRAPPEE.md](docs/WRAPPEE.md).

## Preview

| Gallery: the latest real renders | SolidCraft: enclosure fitted to a board | VectorCraft: cleanup pass |
|---|---|---|
| ![Gallery](docs/screenshots/dashboard.png) | ![SolidCraft](docs/screenshots/craft-solid.png) | ![VectorCraft](docs/screenshots/craft-vector.png) |

*Our webapp (:11245), not the Craft apps' native UIs. The front page is a gallery of
the newest renders on this machine, failures included; each craft page plays back its last run.*

| Hands-in: a run, step by step | Depot: every run, with its picture |
|---|---|
| ![Hands-in](docs/screenshots/hands-in.png) | ![Depot](docs/screenshots/depot.png) |

## What You Can Do

**How it runs**: headless by default. Each demo shells to the installed CLI and writes into
`outbox/<app>/<demo>/`. Tick **Watch it build** and the same run streams every step over SSE,
artifacts appearing as each step finishes; a failed step shows its return code and stderr
instead of a green tick. The Craft apps do not need to be open, and the demos never touch your
Craft documents.

| Direction | Artifacts | Notes |
|---|---|---|
| **Hands-in** | prompts, topics, demo footage, source plates, MIDI | typed in the webapp; MCP `run_demo` uses each demo's default prompt |
| **Hands-out** | DXF/PDF/SVG, DOCX, XLSX, PPTX+GIF, MP4, WAV, `.pcraft`, EDL, PNG/JPG | `outbox/<app>/<demo>/` with `run.json` and the engine log |

- **Watch a cut happen**: FilmCraft imports two clips, builds a 24 fps sequence, applies a
  12-frame cross dissolve, exports H.264 and renders the frame inside the dissolve.
- **Hear the difference**: SoundCraft bounces a 16-note MIDI melody dry on the built-in synth,
  then through Valhalla Supermassive and bounces it wet, with waveform and piano-roll frames.
- **Watch a drawing appear**: PhotoCraft draws a lighthouse in nine stroke stages; playback is
  the drawing itself.
- **Compare models honestly**: the pelican-on-a-bicycle benchmark, same prompt through
  PhotoCraft and VectorCraft. The ugliness is the measurement.
- **Change a dimension, watch it rebuild**: SolidCraft rebuilds a parametric bracket in three
  variants and refits its enclosure to a board you name, with STEP/STL/3MF and mass per body.
- **Measure, don't assert**: the VectorCraft cleanup pass reports anchors before and after and a
  pixel diff; the PdfCraft outline rebuild scores itself against the outline it deleted; the
  GridCraft macro is dry-run before it writes and refuses bad input by naming the cell.
- **Keep every run**: each run gets a folder and a manifest; older runs move to `_history`
  instead of being overwritten.
- **Chain apps**: fifteen readymade multi-app flows (cover factory, photo book, data deck,
  product sheet, audiobook art, score-driven cut) that you can run, edit or reorder.
- **Local first**: AI steps use Ollama; if it is down the CLI half still runs and the AI step is
  marked skipped, never faked.

## The apps

Demo counts exclude the capability map every app also has. The list below is the core set; the
app itself lists about 40 apps and the registry is the source of truth.

| App | Local alternative to | Demos | Watch / listen | Details |
|---|---|---|---|---|
| CADCraft | AutoCAD / BricsCAD | 1 | - | [cad](docs/apps/cad.md) |
| DeckCraft | PowerPoint / Keynote | 2 | transition reel | [deck](docs/apps/deck.md) |
| DesignCraft | Adobe InDesign | 1 | - | [design](docs/apps/design.md) |
| EffectCraft | After Effects | 1 | - | [effect](docs/apps/effect.md) |
| FigCraft | Figma | 2 | - | [fig](docs/apps/fig.md) |
| FilmCraft | Premiere Pro | 5 | timeline cut, interchange kit | [film](docs/apps/film.md) |
| GridCraft | Excel | 4 | topic report | [grid](docs/apps/grid.md) |
| TextureCraft | Substance 3D Painter | 2 | textured prop for Godot | [texture](docs/apps/texture.md) |
| SoundCraft | Ableton Live / Pro Tools | 2 | dry vs VST3 | [sound](docs/apps/sound.md) |
| WordCraft | Microsoft Word | 2 | - | [word](docs/apps/word.md) |
| PdfCraft | Acrobat Pro | 2 | - | [pdf](docs/apps/pdf.md) |
| LightCraft | Lightroom | 1 | before and after | [light](docs/apps/light.md) |
| PhotoCraft | Photoshop | 4 | plate grade, lighthouse | [photo](docs/apps/photo.md) |
| VectorCraft | Illustrator | 2 | - | [vector](docs/apps/vector.md) |
| SolidCraft (community) | Autodesk Fusion | 2 | parametric bracket | [solid](docs/apps/solid.md) |
| DJCraft (community) | Rekordbox / Traktor | 1 | Camelot wheel check | [WRAPPEE](docs/WRAPPEE.md) |
| SynthCraft (community) | VCV Rack | 1 | rendered WAV and waveform | [WRAPPEE](docs/WRAPPEE.md) |
| OrganCraft (community) | Hauptwerk / GrandOrgue | 1 | temperament chart | [WRAPPEE](docs/WRAPPEE.md) |
| GameCraft (community) | GDevelop | 1 | forged game and glTF | [WRAPPEE](docs/WRAPPEE.md) |
| DevCraft (community) | developer dashboards | 1 | GUI tour: drives the real window | [WRAPPEE](docs/WRAPPEE.md) |
| SMBCraft (community) | small-business back office | 1 | GUI tour of the demo company, in a throwaway profile | [WRAPPEE](docs/WRAPPEE.md) |

Full catalog and the demo contract: [docs/apps/README.md](docs/apps/README.md).

## Hands-in: see it, hear it

**Hands-in** is the player for demos worth watching: the picture on the left, the CLI steps on
the right. A live run fills in as the engine works. A finished run can be played back, paused,
stepped and scrubbed at 0.5x to 4x without running it again, also from the Depot, because
`run.json` keeps the steps and the files each one made. A hands-in run also starts the Craft app if it is not running,
brings its window to the foreground and maximises it before the first CLI step, so the app is
on screen while the demo runs. The demo still goes through the headless CLI - the run manifest
records whether the window actually reached the foreground, so a refusal is visible rather
than assumed.

Sound makes the point literally: the melody demo writes `melody_dry.wav` and
`melody_surge.wav`, so you hear the same notes with and without the reverb instead of reading
a claim about it. The lighthouse demo saves a frame per stroke, so playback is the drawing.

## Install

1. **Install the Craft apps** you want to demo from <https://getartcraft.com>. This repo ships
   no engines; a missing app returns `wrappee_missing` and its page shows a MOCK badge.
2. **Claude Desktop**: download `craftapp-demobench-mcp.mcpb` from the
   [latest release](https://github.com/sandraschi/craftapp-demobench-mcp/releases/latest) and open it.
   The bundle registers the MCP server and carries the built webapp. Ask Claude to
   `craft(operation="open_ui")` and it starts the UI on <http://127.0.0.1:11246> and opens it in
   your browser (no Node.js needed).
3. **Webapp from a source checkout**: with uv and Node.js installed, run `start.bat`, then open
   <http://127.0.0.1:11245> (backend on :11246). Or run `just web-bundle` once and use
   `open_ui` from a checkout too.

Manual config, other clients and validation: [INSTALL.md](INSTALL.md).

## Example prompts

- "List the Craft apps installed here, then run the FilmCraft timeline cut and show me the
  transition frame."
- "Run the SoundCraft melody demo and compare the dry and reverb bounces."
- "Build a photo-book flow: grade the plate, lay out the spread, combine the PDF."

## Companions

| Companion | Role | Required? |
|---|---|---|
| ArtCraft apps | the engines every demo drives | yes, per app you demo |
| Ollama | local AI steps (topics, briefs, notes) | optional - the CLI half still runs |
| GridCraft web build | embedded in `/studio` via `scripts/fetch-gridcraft-web.ps1` | optional |

## Documentation

| Doc | Contents |
|---|---|
| [INSTALL.md](INSTALL.md) | All install paths, MCP config, validation |
| [docs/ONBOARDING.md](docs/ONBOARDING.md) | Install the apps, pick a model, first demo |
| [docs/WRAPPEE.md](docs/WRAPPEE.md) | What ArtCraft is, app by app |
| [docs/apps/](docs/apps/README.md) | One page per Craft app: demos, artifacts, gaps |
| [docs/TOOLS.md](docs/TOOLS.md) | `craft` operations, prompts, resources |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Env vars and ports |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Dev loop, tests, gates |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Missing wrappee, Ollama down, engine stderr |
| [docs/FREE_VST3_SET.md](docs/FREE_VST3_SET.md) | Free VST3s used by the audio demos |
| [CHANGELOG.md](CHANGELOG.md) | Releases |

## Requirements

Windows 11 - the demos target the installed Windows CLIs. One or more Craft apps. Ollama with a
pulled model for the AI steps. Running the webapp from source needs uv, Node.js and Bun; see
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Licence

The code in this repo is (c) Sandra Schipal, licensed MIT OR Apache-2.0 at your option (see
[LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE)). The Craft apps and their
engines are licensed separately by ArtCraft.
