"""Things that went wrong in a release once and must not again."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from democraft_mcp import __version__
from democraft_mcp.compat import _CACHE, probe_versions
from democraft_mcp.crafts import APPS
from democraft_mcp.paths import is_artifact

ROOT = Path(__file__).resolve().parents[1]


def _toml(rel: str) -> dict:
    return tomllib.loads((ROOT / rel).read_text(encoding="utf-8"))["project"]


def test_every_version_number_agrees():
    """0.5.1 shipped a UI that called itself 0.4.0."""
    seen = {
        "pyproject.toml": _toml("pyproject.toml")["version"],
        "mcpb/pyproject.toml": _toml("mcpb/pyproject.toml")["version"],
        "manifest.json": json.loads((ROOT / "manifest.json").read_text("utf-8"))["version"],
        "mcpb/manifest.json": json.loads((ROOT / "mcpb/manifest.json").read_text("utf-8"))[
            "version"
        ],
    }
    assert set(seen.values()) == {__version__}, seen


def test_bundle_declares_the_same_dependencies_as_the_repo():
    """0.5.1 shipped a bundle without any (BUG-110). The window tours need the `gui` extra."""
    gui = _toml("pyproject.toml")["optional-dependencies"]["gui"]
    assert sorted(_toml("mcpb/pyproject.toml")["dependencies"]) == sorted(
        [*_toml("pyproject.toml")["dependencies"], *gui]
    )


def test_by_products_are_not_artifacts(tmp_path):
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "iso.cpython-311.pyc").write_bytes(b"x")
    (tmp_path / "plan.png").write_bytes(b"x")
    assert [p.name for p in tmp_path.rglob("*") if is_artifact(p)] == ["plan.png"]


def test_only_storytold_apps_are_credited_to_storytold():
    core = {a.key for a in APPS if a.family == "core"}
    assert core == {a.key for a in APPS if a.maker == "Storytold"} - {"anything"}
    for a in APPS:
        assert re.fullmatch(r"Storytold|Tangency Labs|sandraschi", a.maker), a.key


def test_probe_versions_survives_missing_binaries(tmp_path):
    ghost = tmp_path / "ghost-cli.exe"
    probe_versions([ghost])
    assert str(ghost) not in _CACHE
