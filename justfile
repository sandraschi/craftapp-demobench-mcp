set windows-shell := ["powershell.exe", "-NoProfile", "-Command"]

UV := "C:\\Users\\sandr\\.local\\bin\\uv.exe"

serve:
    {{UV}} sync --extra dev
    {{UV}} run python -m democraft_mcp.server

test:
    {{UV}} run pytest -q

lint:
    {{UV}} run ruff check .
    {{UV}} run ruff format --check .

fmt:
    {{UV}} run ruff check . --fix
    {{UV}} run ruff format .

web-install:
    cd webapp; C:\Users\sandr\.bun\bin\bun.exe install

web-build:
    cd webapp; C:\Users\sandr\.bun\bin\bun.exe run build

# Copy the built webapp into the package so the release bundle can serve it (run before mcpb-pack).
web-bundle: web-build
    if (Test-Path src/democraft_mcp/web) { Remove-Item -Recurse -Force src/democraft_mcp/web }; Copy-Item -Recurse webapp/dist src/democraft_mcp/web

web-check:
    cd webapp; C:\Users\sandr\.bun\bin\bun.exe run check

e2e:
    cd webapp; C:\Users\sandr\.bun\bin\bun.exe run e2e

mcpb-pack:
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/mcpb-pack.ps1

bootstrap:
    {{UV}} sync --extra dev
    pre-commit install
    cd webapp; C:\Users\sandr\.bun\bin\bun.exe install

ci: lint test web-check web-build
    @echo "ci green."
