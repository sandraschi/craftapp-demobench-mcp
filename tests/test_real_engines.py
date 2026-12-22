"""The demos that draw from engine output, run against the installed apps.

Skipped where an app is missing (GitHub's runner has none), so the coverage gate in
pyproject.toml is meant for a machine that has them.
"""

from __future__ import annotations

import pytest

from democraft_mcp.better_demos import BETTER
from democraft_mcp.covers import cover
from democraft_mcp.crafts import BY_KEY, run_demo
from democraft_mcp.real_demos import REAL


@pytest.mark.parametrize(("app", "demo"), sorted([*REAL, *BETTER]))
def test_demo_runs_its_engine_and_leaves_a_picture(tmp_path, app, demo):
    if not BY_KEY[app].installed():
        pytest.skip(f"{app} is not installed")
    res = run_demo(app, demo, tmp_path, model="none")
    assert res["success"] is True, res["message"]
    assert res["cli_steps"], "the engine must have run"
    assert cover(tmp_path / app / demo, app) is not None
