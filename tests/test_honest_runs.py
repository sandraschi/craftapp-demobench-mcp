"""A run counts as a success only when the app really ran. Nine demos once passed without it."""

from __future__ import annotations

import inspect
import json
import re

import pytest

from democraft_mcp import crafts, real_demos, recipes
from democraft_mcp.covers import cover
from democraft_mcp.crafts import APPS, BY_KEY, run_demo


def _needs(*keys: str):
    missing = [k for k in keys if not BY_KEY[k].installed()]
    return pytest.mark.skipif(bool(missing), reason=f"not installed: {missing}")


def test_every_demo_has_code_behind_it():
    source = inspect.getsource(crafts.run_demo)
    legacy = set(re.findall(r'k == "([a-z]+)"', source)) | {"photo", "vector"}
    empty = [
        f"{a.key}/{d.id}"
        for a in APPS
        for d in a.demos
        if d.id != "capability-map" and (a.key, d.id) not in recipes.RECIPES and a.key not in legacy
    ]
    assert empty == []


@_needs("grid")
def test_a_demo_that_starts_nothing_is_a_failure(tmp_path, monkeypatch):
    monkeypatch.setitem(recipes.RECIPES, ("grid", "macro-replay"), lambda ctx: None)
    res = run_demo("grid", "macro-replay", tmp_path)
    assert res["success"] is False
    assert res["error_type"] == "not_run"


@_needs("grid")
def test_a_failed_step_fails_the_run_and_is_written_down(tmp_path, monkeypatch):
    def broken(ctx):
        ctx.do(["no-such-verb"])

    monkeypatch.setitem(recipes.RECIPES, ("grid", "macro-replay"), broken)
    res = run_demo("grid", "macro-replay", tmp_path)
    assert res["success"] is False
    assert res["error_type"] == "engine_error"
    saved = json.loads((tmp_path / "grid" / "macro-replay" / "run.json").read_text("utf-8"))
    assert saved["success"] is False


@_needs("anything")
@pytest.mark.parametrize("demo", ["study-and-spec", "oracle-check"])
def test_craft_anything_measures_instead_of_claiming(tmp_path, demo):
    res = run_demo("anything", demo, tmp_path)
    assert res["success"] is True, res["message"]
    assert res["cli_steps"], "the engine must have run"
    assert cover(tmp_path / "anything" / demo, "anything") is not None


@_needs("maker")
def test_the_linter_has_to_catch_the_planted_faults(tmp_path, monkeypatch):
    assert run_demo("maker", "gcode-nesting", tmp_path)["success"] is True
    real = real_demos.ask

    def blind(ctx, argv):
        data, res = real(ctx, argv)
        if "rosette-sabotaged.gcode" in argv:
            data = {**data, "passes_safety": True, "errors": []}
        return data, res

    monkeypatch.setattr(real_demos, "ask", blind)
    res = run_demo("maker", "gcode-nesting", tmp_path)
    assert res["success"] is False
    assert res["error_type"] == "wrong_result"


def test_cover_skips_blank_pages_and_inputs(tmp_path):
    from PIL import Image

    run = tmp_path / "x"
    run.mkdir()
    Image.effect_noise((200, 200), 80).convert("RGB").save(run / "input-color.png")
    Image.new("RGB", (900, 900), "white").save(run / "page.png")
    assert cover(run, "pdf") is None
    Image.effect_noise((200, 200), 80).convert("RGB").save(run / "render.png")
    assert cover(run, "pdf").name == "render.png"
