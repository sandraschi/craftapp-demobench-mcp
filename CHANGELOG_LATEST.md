# craftapp-demobench-mcp 0.5.2 (2026-12-22)

Please replace 0.5.0 and 0.5.1 with this version.

- **The 0.5.1 bundle did not install its dependencies**, so it failed to start on most machines. Fixed.
- **Nine demos never ran their app and still reported success.** Two of them, both for Craft Anything, wrote invented measurements. They have been replaced with demos that run the engine and check its answer. Discard any earlier output of the Craft Anything demos "study-and-spec" and "oracle-check".
- A run now counts as a success only if the engine ran and every step worked.
- New or rewritten demos with real pictures for CADCraft, MaterialCraft, LightCraft, PdfCraft, DesignCraft, SplatCraft, DJCraft, RobotCraft, MakerCraft, WriterCraft, TravelCraft, CoderCraft, AppCraft and SportsCraft.
- The start page no longer claims the backend is down while it reads app versions.

## Known issues

- SportsCraft's demo fails on purpose: the engine predicts the same pace for 1500 m and a marathon.
- MoneyCraft's Stripe demo fails: the commands are not in the current MoneyCraft build.
- The GUI stepper works only for DevCraft, on Windows.

Install: download `craftapp-demobench-mcp.mcpb` and open it in Claude Desktop, or run `install.ps1`.
