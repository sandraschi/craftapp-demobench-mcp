# docs/DEVELOPMENT.md

Onboarding is required for this repo (wrappees = the Craft apps), so no
N/A rationale applies.

## Loop

```powershell
uv sync --extra dev
uv run pytest -q
uv run ruff check .; uv run ruff format --check .
cd webapp; bun install; bun run check; bun run build
```

Or `just ci` (lint + test + web-check + web-build).

## Adding a demo

Add a `Demo` to the app in `src/democraft_mcp/crafts.py`, wire its CLI argv in
`run_demo`, add an example object to `assets/prompts/examples.json`. Demos must
execute a real CLI - dry-run short-circuit only for account-gated features,
declared via `requires: artcraft-account`.

## Test doubles

Declared only: `run_demo` accepts any `outbox` dir (tests use tmp). No mocks
of CLI results - tests run the real headless CLIs.
