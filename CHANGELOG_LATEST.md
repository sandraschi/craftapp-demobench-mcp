# craftapp-demobench-mcp 0.7.0 (2026-12-24)

Window tours: watch the real app being used, not only its command line.

- **DevCraft**: Today, Week, the night sky (grouped, replayed over half a year, searched) and the File menu.
- **SMBCraft** (new): first run, a filled demo company, invoices, timesheet, workflows, command palette, skins and layout. It runs in a throwaway profile, so your own books are never opened.
- Tours play in Hands-in step by step, with a caption and a check per step. The bundle installs what they need.
- Screenshots show only the app, never a notification on top of it.
- Fixed: the WordCraft report demo works with WordCraft 0.22.
- Fixed: a tour could hang at launch while another program was not answering.

## Known issues

- The SMBCraft tour needs a build from source at 0682fb1 or later; the 0.4.0 release has no control names yet and the tour stops with "control not found".
- DevCraft 0.10.0 skips the night sky steps; they need 710d353 or later.
- MoneyCraft's Stripe demo needs a build from source at eba4141 or later, SportsCraft's race demo one at db4d9e1 or later.
- Runs made before 0.6.0 have no list of steps to play back.
- Window tours work on Windows only and take over the mouse and keyboard for about a minute.

Install: download `craftapp-demobench-mcp.mcpb` and open it in Claude Desktop, or run `install.ps1`.
