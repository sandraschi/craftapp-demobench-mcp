"""GUI stepper: the parts that need no desktop (naming, report, error paths)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from democraft_mcp import gui_stepper as gs
from democraft_mcp import recipes
from democraft_mcp.crafts import BY_KEY


def test_gui_exe_for_maps_cli_and_mcp_names():
    assert gs.gui_exe_for(Path("C:/x/cadcraft-cli.exe")) == Path("C:/x/cadcraft.exe")
    assert gs.gui_exe_for(Path("C:/x/synthcraft-mcp.exe")) == Path("C:/x/synthcraft.exe")
    assert gs.gui_exe_for(Path("C:/x/plain.exe")) == Path("C:/x/plain.exe")


def test_steps_markdown_lists_every_step_and_screenshots():
    steps = [
        gs.Step(1, "launch", "x.exe", "-", True, "window is visible", ms=900),
        gs.Step(2, "screenshot", "launched", "-", True, "10x10 px", shot="02-launched.png"),
        gs.Step(3, "click", "nav.9", "id", False, "control not found | gone"),
    ]
    md = gs.steps_markdown("Tour", steps, "note")
    assert "2 of 3 steps passed." in md
    assert "![step 2](02-launched.png)" in md
    assert "FAILED: control not found / gone" in md  # the pipe must not break the table


def test_dev_demo_is_registered_with_hero_data():
    app = BY_KEY["dev"]
    assert app.family == "community" and app.maker == "sandraschi"
    assert ("dev", "gui-tour") in recipes.RECIPES
    assert app.demos[0].id == "gui-tour"


def test_dev_tour_reports_missing_window(tmp_path):
    ctx = recipes.RunCtx(
        app_key="dev",
        cli=tmp_path / "devcraft-mcp.exe",
        run_dir=tmp_path,
        topic="",
        ai={},
        do_with=lambda *a, **k: {},
        inputs=[],
        program_files=tmp_path,
    )
    res = recipes.dev_gui_tour(ctx)
    assert res and res["success"] is False and res["error_type"] == "wrappee_missing"


def test_dev_tour_reports_missing_driver(tmp_path, monkeypatch):
    (tmp_path / "devcraft.exe").write_bytes(b"")

    def no_driver():
        raise gs.GuiDriverMissing("GUI demos need pywinauto")

    monkeypatch.setattr(gs, "require_driver", no_driver)
    ctx = recipes.RunCtx(
        app_key="dev",
        cli=tmp_path / "devcraft-mcp.exe",
        run_dir=tmp_path,
        topic="",
        ai={},
        do_with=lambda *a, **k: {},
        inputs=[],
        program_files=tmp_path,
    )
    res = recipes.dev_gui_tour(ctx)
    assert res and res["error_type"] == "gui_driver_missing"
    assert "uv sync --extra gui" in res["recovery"]


@pytest.mark.skipif(
    os.getenv("DEMOCRAFT_GUI_TESTS") != "1" or not BY_KEY["dev"].installed(),
    reason="opens a real window and takes the foreground: set DEMOCRAFT_GUI_TESTS=1",
)
def test_dev_gui_tour_drives_the_real_window(tmp_path):
    from democraft_mcp.crafts import PROGRAM_FILES, cli_run

    ctx = recipes.RunCtx(
        app_key="dev",
        cli=BY_KEY["dev"].cli_path,
        run_dir=tmp_path,
        topic="",
        ai={},
        do_with=lambda exe, argv, **kw: cli_run(exe, argv, tmp_path, **kw),
        inputs=[],
        program_files=PROGRAM_FILES,
    )
    res = recipes.dev_gui_tour(ctx)
    assert res is None, res
    assert (tmp_path / "gui-report.md").is_file()
    assert list(tmp_path.glob("*.png"))
