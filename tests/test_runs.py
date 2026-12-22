"""The gallery, the Depot and the player all read runs through `democraft_mcp.runs`."""

import json

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from democraft_mcp import runs
from democraft_mcp.api import create_app
from democraft_mcp.covers import cover, side_by_side, trim


def _picture(path, size=(320, 200)):
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.effect_noise(size, 90).convert("RGB")
    im.save(path)


def _run(folder, started, success=True, **extra):
    folder.mkdir(parents=True, exist_ok=True)
    data = {"started": started, "success": success, "message": "m", "steps": [], **extra}
    (folder / "run.json").write_text(json.dumps(data), encoding="utf-8")


def test_a_watched_run_becomes_the_newest(tmp_path):
    demo = tmp_path / "cad" / "house-plan"
    _run(demo, "2026-12-01T10:00:00+00:00")
    _picture(demo / "old.png")
    _run(demo / "jobs" / "j1", "2026-12-02T10:00:00+00:00")
    _picture(demo / "jobs" / "j1" / "new.png", (400, 100))

    (newest,) = runs.newest(tmp_path)
    assert newest["run_id"] == "j1"
    assert newest["cover"]["url"] == "/api/artifacts/cad/house-plan/jobs/j1/new.png"
    assert (newest["cover"]["width"], newest["cover"]["height"]) == (400, 100)

    everything = runs.everything(tmp_path)
    assert [(r["run_id"], r["latest"]) for r in everything] == [("j1", True), ("direct", False)]
    assert everything[1]["files"] == ["old.png"], "a run must not list its neighbour's files"


def test_what_went_in_is_not_shown_as_what_came_out(tmp_path):
    folder = tmp_path / "word" / "demo-report"
    _picture(folder / "painting.jpg")
    assert cover(folder, "word", inputs=["painting.jpg"]) is None
    assert cover(folder, "word").name == "painting.jpg"


def test_gallery_tells_pictures_failures_and_plain_runs_apart(tmp_path):
    _run(tmp_path / "cad" / "house-plan", "2026-12-02T10:00:00+00:00")
    _picture(tmp_path / "cad" / "house-plan" / "plan.png")
    _run(tmp_path / "book" / "search-and-info", "2026-12-01T10:00:00+00:00", success=False)
    _run(tmp_path / "cad" / "capability-map", "2026-12-03T10:00:00+00:00")
    _run(tmp_path / "cad" / "retired-demo", "2026-12-03T10:00:00+00:00")

    client = TestClient(create_app(outbox=tmp_path))
    found = client.get("/api/gallery").json()
    assert [(t["name"], t["demo"]) for t in found["tiles"]] == [("CADCraft", "house-plan")]
    assert client.get(found["tiles"][0]["url"]).status_code == 200
    assert [(o["demo"], o["success"]) for o in found["others"]] == [("search-and-info", False)]
    assert found["others"][0]["maker"] == "sandraschi"
    listed = {r["demo"] for r in client.get("/api/runs").json()["runs"]}
    assert "retired-demo" in listed, "the Depot keeps runs of retired demos"


def test_archived_runs_point_at_the_history_route(tmp_path):
    old = tmp_path / "_history" / "cad" / "house-plan" / "20261201_100000"
    _run(old, "2026-12-01T10:00:00+00:00")
    _picture(old / "plan.png")
    client = TestClient(create_app(outbox=tmp_path))
    (run,) = client.get("/api/runs").json()["runs"]
    assert run["run_id"] == "20261201_100000"
    assert client.get(run["cover"]["url"]).headers["content-type"] == "image/png"


def test_trim_crops_a_page_to_its_print(tmp_path):
    page = Image.new("RGB", (1000, 1400), "white")
    ImageDraw.Draw(page).rectangle((100, 100, 500, 400), fill="navy")
    page.save(tmp_path / "p.png")
    trim(tmp_path / "p.png")
    with Image.open(tmp_path / "p.png") as im:
        assert im.size == (501, 401)

    Image.new("RGB", (100, 100), "white").save(tmp_path / "blank.png")
    trim(tmp_path / "blank.png")
    with Image.open(tmp_path / "blank.png") as im:
        assert im.size == (100, 100)


def test_side_by_side_keeps_both_pages(tmp_path):
    for name, colour in (("a.png", "red"), ("b.png", "blue")):
        Image.new("RGB", (100, 80), colour).save(tmp_path / name)
    side_by_side([tmp_path / "a.png", tmp_path / "b.png"], tmp_path / "out.png", gap=10)
    with Image.open(tmp_path / "out.png") as im:
        assert im.size == (230, 100)
        assert im.getpixel((50, 50)) == (255, 0, 0)
        assert im.getpixel((160, 50)) == (0, 0, 255)
