# craftapp-demobench-mcp 0.6.0 (2026-12-23)

A new web UI, built around the pictures the apps make.

- **Gallery**: the front page shows real output from your installed apps, with a filter by maker. A failed demo gets a red tile that says why.
- **Hands-in is a player**: the picture on one side, the steps on the other. Watch a run live, or play back the last one without running it again.
- **Depot**: a picture for every run that made one, how it ended, and a page per run with all its files.
- **Apps** are grouped by maker.
- Fixed: runs started from the web UI linked to the wrong files and were missing from the gallery and the Depot.
- Fixed: a demo's input picture could be shown as its result.
- The WordCraft, GridCraft and DocCraft demos now make pages worth looking at.

## Known issues

- SportsCraft's race demo fails unless SportsCraft is built from source at db4d9e1 or later.
- MoneyCraft's Stripe demo fails: the commands are not in the current MoneyCraft build.
- Runs made before 0.6.0 have no list of steps to play back.
- The GUI stepper works only for DevCraft, on Windows.

Install: download `craftapp-demobench-mcp.mcpb` and open it in Claude Desktop, or run `install.ps1`.
