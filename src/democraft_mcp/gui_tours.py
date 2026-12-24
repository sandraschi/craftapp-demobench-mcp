"""Guided tours of real app windows, driven by automation id through Windows UI Automation.

A tour is a success only if every step did what it should: a tab reports itself selected, a
field holds what was typed, a label changed. Each step is logged as the run goes, with the
screenshots, so the player can show a tour like any other run.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from . import gui_stepper as gs

if TYPE_CHECKING:
    from .recipes import RunCtx


def _tour(
    ctx: RunCtx,
    name: str,
    walk: Callable[[gs.GuiSession], None],
    note: str,
    args: tuple[str, ...] = (),
    env: dict[str, str] | None = None,
) -> dict | None:
    exe = gs.gui_exe_for(ctx.cli)
    if not exe.is_file():
        return {
            "success": False,
            "message": f"{name} window not installed at {exe}",
            "error_type": "wrappee_missing",
            "recovery": f"Install or build {name}, then retry.",
        }
    try:
        gs.require_driver()
    except gs.GuiDriverMissing as e:
        return {
            "success": False,
            "message": str(e),
            "error_type": "gui_driver_missing",
            "recovery": "Run: uv sync --extra gui",
        }
    failure = None
    session = gs.GuiSession(exe, ctx.run_dir, name, args=args, env=env, on_step=ctx.log_step)
    try:
        with session as g:
            walk(g)
    except gs.GuiStepFailed as e:
        failure = str(e)
    session.write_report(f"{name} GUI tour", note)
    if failure:
        return {
            "success": False,
            "message": failure,
            "error_type": "gui_step_failed",
            "recovery": "See gui-report.md for the step table and the last screenshot.",
        }
    return None


# --------------------------------------------------------------------------- DevCraft


def dev_gui_tour(ctx: RunCtx) -> dict | None:
    """DevCraft: today, the week, and the fleet as a night sky. Nothing is saved.

    The todo field is typed into and cleared, the sky is searched, regrouped, replayed and reset,
    the theme is toggled and put back.
    """

    def walk(g: gs.GuiSession) -> None:
        # A fresh start shows the welcome overlay (the kanban sits behind it). Leave it by id;
        # the text is only the fallback for DevCraft builds from before the ids.
        g.click(
            aid="welcome.enter_workspace",
            text="Enter Workspace ->",
            ctype=gs.BUTTON,
            optional=True,
            say="Leave the welcome screen",
        )
        g.click(aid="nav.0", ctype=gs.TAB, say="Open Today")
        g.expect_selected("nav.0")
        g.shot("today")
        if g.has("devcraft.todo_input"):
            typed = "Typed by the demobench - not saved"
            g.type_text("devcraft.todo_input", typed, say="Type a todo")
            g.shot("todo-typed")
            g.type_text("devcraft.todo_input", "", say="Clear it again")
        else:
            g.skip("todo", "devcraft.todo_input", "the Todos card is folded in this profile")

        g.click(aid="nav.20", ctype=gs.TAB, say="Open Week")
        g.expect_selected("nav.20")
        g.shot("week")

        g.click(aid="nav.1", ctype=gs.TAB, say="Open Graphs")
        g.expect_selected("nav.1")
        # The sky needs a measurement and a build with its ids. Without either, say so.
        if g.wait_for("sky.by_domain"):
            g.shot("night-sky")
            g.click(aid="sky.by_domain", say="Group the stars by craft domain")
            g.shot("sky-by-domain", settle=1.0)
            before = g.label_of("sky.week")
            g.click(aid="sky.replay", say="Replay half a year")
            time_moved = g.expect_label("sky.week", differs_from=before, within=4.0)
            g.shot("sky-replay", settle=2.0)
            g.click(aid="sky.replay", say=f"Pause at {time_moved[1]}")
            g.click(aid="sky.reset", say="Reset the view")
            g.expect_label("sky.week", equals=before)
            g.type_text("sky.search", "devcraft", say="Find one checkout")
            g.shot("sky-found", settle=2.5)
            g.type_text("sky.search", "", say="Clear the search")
            g.click(aid="sky.by_language", say="Group by language again")
            g.click(aid="sky.reset", say="Reset the view")
        else:
            g.skip("night sky", "sky.by_domain", "no measurement yet, or an older DevCraft")

        g.click(aid="nav.0", ctype=gs.TAB, say="Back to Today")
        g.click(aid="file", ctype=gs.BUTTON, say="Open the File menu")
        g.expect_ids(["action.shell.quit", "action.shell.open_db", "run.devcraft_refresh"])
        g.press("{ESC}", say="Close it")
        # The theme button lives in the status bar, which the user can hide (a persisted
        # setting). The tour never changes that setting: with the bar hidden it skips the check.
        if g.has("shell.theme_toggle"):
            before = g.label_of("shell.theme_toggle")
            g.click(aid="shell.theme_toggle", ctype=gs.BUTTON, say="Switch light and dark")
            g.expect_label("shell.theme_toggle", differs_from=before)
            g.shot("other-theme")
            g.click(aid="shell.theme_toggle", ctype=gs.BUTTON, say="Switch back")
            g.expect_label("shell.theme_toggle", equals=before)
        else:
            g.skip("theme toggle", "shell.theme_toggle", "status bar is hidden in this profile")

    return _tour(
        ctx,
        "DevCraft",
        walk,
        "The real DevCraft window was driven through Windows UI Automation. Controls were "
        "found by automation id first, by visible text only as a fallback. Nothing was saved.",
    )


# --------------------------------------------------------------------------- SMBCraft


def smb_gui_tour(ctx: RunCtx) -> dict | None:
    """SMBCraft: from an empty company to a running one, in a throwaway profile.

    The app gets its own database, craft folder and bus in a temp folder that is deleted
    afterwards, so the user's company is never opened.
    """
    home = Path(tempfile.mkdtemp(prefix="demobench-smb-"))
    # A variable that names a real craft database or bus must not reach the app.
    env = {
        **{k: v for k, v in os.environ.items() if "CRAFT_" not in k.upper()},
        "LOCALAPPDATA": str(home),
        "CRAFT_BIZ_BUS": str(home / "bus"),
    }

    def page(g: gs.GuiSession, craft: str, nav: str, name: str, shot: str) -> None:
        if craft:
            g.click(aid=f"craft.{craft}", say=f"Open {name}")
            g.click(aid=nav, say=f"Show its {shot}")
        else:  # below the fold of the sidebar: jump there with the command palette
            g.press("^k", say="Open the command palette")
            g.type_text("palette.query", name, say=f"Search for {name}")
            g.press("{ENTER}", say="Go to the first hit")
            if not g.wait_for(nav):
                raise gs.GuiStepFailed(f"the palette did not open {name}")
        g.expect_selected(nav, ctype=gs.BUTTON)
        g.shot(shot, settle=0.8)

    def walk(g: gs.GuiSession) -> None:
        g.shot("first-run")
        g.click(aid="welcome.explore_demo", ctype=gs.BUTTON, say="Choose the demo company")
        g.click(aid="menu.file", say="Open the File menu")
        g.click(text="Seed All Craft DBs (Demo Company)", say="Give every craft demo records")
        g.click(text="Replace with demo data", say="Yes, in this throwaway profile")
        g.expect_label("status.message", contains="Seeded SMBCraft", within=30)
        g.shot("overview", settle=1.5)

        page(g, "billcraft", "nav.invoices.0", "BillCraft", "invoices")
        page(g, "", "nav.timesheet.0", "TimeCraft", "timesheet")
        page(g, "", "nav.workflows.0", "Workflows", "workflows")

        g.press("^k", say="Open the command palette")
        g.type_text("palette.query", "invoice", say="Search for an invoice")
        g.shot("palette", settle=0.6)
        g.press("{ESC}", say="Close it")

        g.click(aid="craft.helmcraft", say="Back to the cockpit")
        g.click(aid="nav.dashboard.0", say="Show the overview")
        before = g.label_of("view.skin")
        g.click(aid="view.skin", say="Open the skin menu")
        g.click(aid="skin.8", say="Pick another skin")
        _, now = g.expect_label("view.skin", differs_from=before)
        g.shot(now.split(":")[-1].strip().lower().replace(" ", "-") + "-skin")
        g.click(aid="view.layout", say="Open the layout menu")
        g.click(aid="layout.rail", say="Pick the narrow rail")
        g.expect_ids(["craft.billcraft", "nav.dashboard.0", "page.filter"])
        g.shot("rail-layout")

    try:
        return _tour(
            ctx,
            "SMBCraft",
            walk,
            "The real SMBCraft window was driven through Windows UI Automation in a throwaway "
            "profile: its own database, craft folder and bus, deleted afterwards. The company on "
            "screen is SMBCraft's demo company.",
            args=("--db", str(home / "smbcraft.db")),
            env=env,
        )
    finally:
        shutil.rmtree(home, ignore_errors=True)


TOURS = {
    ("dev", "gui-tour"): dev_gui_tour,
    ("smb", "gui-tour"): smb_gui_tour,
}
