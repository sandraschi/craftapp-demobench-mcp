---
created: 2026-12-16T12:55:00+01:00
agent: claude
model: claude-sonnet-5-5
status: done
tags: [craftapp-demobench-mcp, python, devcraft, craft-biz, release, gui-stepper, handover]
pinned_head: 91d3dd7
pinned_dirty: 0
---

## What's happening right now

Nothing is in flight. craftapp-demobench-mcp 0.5.1 is released (web UI inside the .mcpb), the GUI stepper with the DevCraft gui-tour is on main, and DevCraft plus craft-biz carry the automation ids it needs. Claude's weekly budget is nearly used up, so this is a clean stop point.

## Last concrete action

- Release v0.5.1: https://github.com/sandraschi/craftapp-demobench-mcp/releases/tag/v0.5.1 (commit 91d3dd7, assets craftapp-demobench-mcp.mcpb, craftapp-demobench-mcp-v0.5.1.mcpb, install.ps1). Verified from the unpacked bundle: craft(operation="open_ui") starts the UI on 127.0.0.1:11246, / and /craft/cad return index.html, /api/crafts returns 40 apps. The page was not opened in a browser.
- Release v0.5.0 (4094da0): first real GitHub release since 0.2.0-beta.2; tag v0.4.0 never had a release.
- b1d4133 stale app-count sweep, 3435ebf gui-tour leaves the welcome overlay by id, bfaa64a GUI stepper plus DevCraft gui-tour (src/democraft_mcp/gui_stepper.py, recipes.py dev_gui_tour, tests/test_gui_stepper.py).
- devcraft 83bde03: welcome.enter_workspace and welcome.show_on_startup ids. Earlier devcraft 071dd8c: ids on nav, menus, shell, todo form.
- craft-biz (devcraft now pins it to tag v0.3.0 instead of a path): crates/craft-biz-ui/src/a11y.rs and ids on the shell, menus and nav rail (commits 03c4e56, 6c353b2, e8d62e2).

## Next step

Fix the two failing money tests, tests/test_recipes.py::test_money_recipes and ::test_money_stripe_reconcile_sim. They fail on a clean main too (assert 142 > 0 and 0 > 0 in the first), and they are why the 55 percent coverage gate cannot go green. Run: uv run --extra dev --extra gui pytest tests -q --no-cov -p no:cacheprovider

## Blockers

None.

## Open items from earlier handovers

- HANDOVER_2026-11-04_0643_unknown_legacy-handover.md: legacy, read-only; its baselines and drift notes are older than the 0.5.0 work.
- Still open, from the work above (not in any earlier handover):
  - Coverage is about 51.5 percent against the 55 percent gate (base was 53.98 percent). The GUI stepper only runs in the opt-in live test (DEMOCRAFT_GUI_TESTS=1). Offline tests with fakes for its lookup logic would help.
  - Ten egui apps have AccessKit off and cannot be driven: craft-showcase, djcraft, lifeboatcraft, magpiecraft, makercraft, modcraft, patterncraft, sportscraft, travelcraft, writercraft. Enabling the accesskit feature is the offered, unrequested next rollout.
  - Only 45 of 65 interactive controls in DevCraft carry ids; buttons inside most views have none. Other apps get ids only when they next build against the new craft-biz.
  - The gui-tour theme check is skipped when the status bar is hidden (it is hidden in Sandra's profile). I found no DevCraft menu item that shows it again.
  - Drift flags remaining: effect, material, light, design, robot, splat, anything.
  - Weak demos that report success despite engine errors.
  - Sandra's own crafts are still grouped under "Storytold ArtCraft"; README and docs/WRAPPEE.md still say "fourteen ArtCraft apps" (left alone on purpose, ask Sandra).
  - Local folder is still D:\Dev\repos\democraft-mcp; renaming it needs the Vite process on :11245 stopped first.
  - A follow-up path sweep of non-Rust and Python repos for hardcoded D:\Dev\repos.
  - lifeboatcraft's local checkout is ahead of origin with another agent's work.
  - devcraft: cargo fmt --all wants to reformat crates/devcraft-mcp/src/mobile.rs and serve.rs (pre-existing drift, left untouched).

## Context the next agent needs

- Release flow for this repo (mcpb only, no Tauri, no zip assets): bump version in pyproject.toml, mcpb/manifest.json and manifest.json, uv lock, rename the Unreleased changelog heading, write CHANGELOG_LATEST.md, run bun run build in webapp/ and copy webapp/dist to src/democraft_mcp/web (gitignored; this is what just web-bundle does), run scripts/mcpb-pack.ps1, then git tag -a vX.Y.Z, push, gh release create with all three dist files. Forgetting the web-bundle step ships a bundle without a UI.
- Worktree workflow I used everywhere: git worktree add --detach D:\Dev\repos\craftapp_wt origin/main, edit, commit with git commit -F (trailers: Agent, Model, Surface, Claude-Session, Co-Authored-By noreply), rebase on origin/main, push origin HEAD:main, then remove the worktree and prune.
- Windows tooling quirks: the winops PowerShell guard rejects any command text containing two Linux command names (the usual text search and last-lines ones), even inside a string; use Select-String and Select-Object -Last. PowerShell > writes UTF-16 (use *> or Set-Content -Encoding ascii). Long jobs go in a .ps1 started with Start-Process and polled under about 58 s per call.
- pywinauto: resolve the window wrapper once and use native FindFirst; calling attributes on the lazy WindowSpecification re-searches the window (about 2.4 s per call). egui tabs only support the UIA Toggle pattern, so tabs are switched with Toggle().
- DevCraft keeps a persisted layout. A DevCraft instance of Sandra's started 2026-12-14 at 04:38 is hers, never stop it. The stepper only terminates the process it launched.
- craft-biz has tag v0.3.0 and devcraft's Cargo.toml was switched from a ../craft-biz path to that tag by another agent (05ae685), so new ids in craft-biz need a new tag before devcraft sees them.
- Standing rules from Sandra: no em dashes anywhere, LF only, single trunk with no leftover branches, no machine-specific paths in shipped code, never remove existing content when applying a standard, agent commits name agent, model and surface.
