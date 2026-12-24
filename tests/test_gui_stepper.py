"""GUI stepper: the parts that need no desktop (naming, report, error paths)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from democraft_mcp import gui_stepper as gs
from democraft_mcp import gui_tours, recipes
from democraft_mcp.crafts import BY_KEY, run_demo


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
    res = gui_tours.dev_gui_tour(ctx)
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
    res = gui_tours.dev_gui_tour(ctx)
    assert res and res["error_type"] == "gui_driver_missing"
    assert "uv sync --extra gui" in res["recovery"]


def test_the_window_may_be_called_app(tmp_path):
    cli = tmp_path / "smbcraft-mcp.exe"
    assert gs.gui_exe_for(cli).name == "smbcraft.exe"
    (tmp_path / "smbcraft-app.exe").write_bytes(b"")
    assert gs.gui_exe_for(cli).name == "smbcraft-app.exe"


def test_a_failed_launch_closes_the_app(tmp_path, monkeypatch):
    closed = []

    class Proc:
        def __init__(self, *a, **k):
            pass

        poll = staticmethod(lambda: None)
        terminate = staticmethod(lambda: closed.append(True))
        wait = staticmethod(lambda timeout: 0)

    def no_window(self):
        raise gs.GuiStepFailed("no window")

    monkeypatch.setattr(gs, "require_driver", lambda: None)
    monkeypatch.setattr(gs.subprocess, "Popen", Proc)
    monkeypatch.setattr(gs.GuiSession, "_attach", no_window)
    seen = []
    session = gs.GuiSession(tmp_path / "x.exe", tmp_path, "X", on_step=seen.append)
    with pytest.raises(gs.GuiStepFailed), session:
        pass
    assert closed == [True]
    assert [(s.action, s.ok, s.say) for s in seen] == [("launch", False, "Open the app")]


def test_a_tour_counts_as_a_run_and_keeps_its_steps(tmp_path, monkeypatch):
    """Window steps are not CLI calls; a tour must still not be reported as `not_run`."""
    if not BY_KEY["dev"].installed():
        pytest.skip("DevCraft is not installed")

    def walk(ctx):
        (ctx.run_dir / "01-today.png").write_bytes(b"x" * 600)
        ctx.log_step(gs.Step(1, "click", "nav.0", "id", True, "invoke", ms=5, say="Open Today"))

    monkeypatch.setitem(recipes.RECIPES, ("dev", "gui-tour"), walk)
    res = run_demo("dev", "gui-tour", tmp_path, model="none")
    assert res["success"] is True, res["message"]
    saved = json.loads((tmp_path / "dev" / "gui-tour" / "run.json").read_text("utf-8"))
    (step,) = saved["steps"]
    assert step["argv"] == ["Open Today", "invoke"]
    assert step["files"] == ["01-today.png"]


@pytest.mark.parametrize("app", ["dev", "smb"])
@pytest.mark.skipif(
    os.getenv("DEMOCRAFT_GUI_TESTS") != "1",
    reason="opens a real window and takes the foreground: set DEMOCRAFT_GUI_TESTS=1",
)
def test_tour_drives_the_real_window(tmp_path, app):
    if not BY_KEY[app].installed():
        pytest.skip(f"{app} is not installed")
    res = run_demo(app, "gui-tour", tmp_path, model="none")
    assert res["success"] is True, res["message"]
    run_dir = tmp_path / app / "gui-tour"
    assert (run_dir / "gui-report.md").is_file()
    assert list(run_dir.glob("*.png"))
