# craftapp-demobench-mcp 0.5.0 (2026-12-16)

The demo bench for the Craft app family. It runs each app's own command-line program for real, records what came out, and shows it in a webapp and over MCP. It ships no engines: install the Craft apps from getartcraft.com first.

## What is new

- **GUI stepper (optional).** Opens a Craft app's real window and drives it through Windows UI Automation, one logged step at a time, with a screenshot per step. Controls are found by automation id first and by visible text as a fallback. First app: DevCraft (`gui-tour`, 23 steps). Needs `uv sync --extra gui` and a DevCraft build with automation ids.
- **Renamed to craftapp-demobench-mcp.** The Python module stays `democraft_mcp`, `DEMOCRAFT_*` env vars and the `democraft://` URI are unchanged, so existing configs keep working. The bundle is now `craftapp-demobench-mcp.mcpb`.
- **New community members:** DJCraft, SynthCraft, OrganCraft, GameCraft and DevCraft, each measuring real engine output. SplatCraft gained `recolor-grey`.
- **BookCraft** joins with read-only and manager round-trip demos, plus integrations and recipes for ContainerCraft, GitCraft, FileCraft, DocCraft, ReveCraft, SplatCraft, DatabaseCraft and the virtualization craft.
- **Portable paths:** no hardcoded drive letters; `DEMOCRAFT_REPOS` points at your checkouts.
- **Docs:** plain-words README, PRD, Help page, and a sweep of stale app counts (the registry lists about 40 apps and 124 demos).

## Known issues

- Two money-recipe tests (`test_money_recipes`, `test_money_stripe_reconcile_sim`) fail, and the 55 percent coverage gate was already below target before this release (about 51.5 percent now, because the GUI code only runs in the opt-in live test).
- Windows only for the GUI stepper and Hands-in focus. Only DevCraft has the automation ids the stepper needs; ten Craft apps still have AccessKit off.

Install: download `craftapp-demobench-mcp.mcpb` and open it in Claude Desktop, or run `install.ps1`. See the README for details.
