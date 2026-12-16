# craftapp-demobench-mcp 0.5.1 (2026-12-16)

0.5.0 shipped the MCP server only. This release adds the web UI to the bundle.

- **Web UI in the bundle.** Install `craftapp-demobench-mcp.mcpb`, then ask Claude to run `craft(operation="open_ui")`. It starts the dashboard on http://127.0.0.1:11246 and opens it in your browser. No Node.js, no checkout.
- Local only: it listens on 127.0.0.1, serves nothing outside the webapp folder, and starts only when you ask for it.
- A source checkout is unchanged (`start.bat` or `just serve` plus the Vite dev server); `just web-bundle` lets a checkout use `open_ui` as well.

Everything else, and the known issues, are as in 0.5.0: two money-recipe tests fail, coverage is below the 55 percent gate, and the GUI stepper works only for DevCraft on Windows.

Install: download `craftapp-demobench-mcp.mcpb` and open it in Claude Desktop, or run `install.ps1`.
