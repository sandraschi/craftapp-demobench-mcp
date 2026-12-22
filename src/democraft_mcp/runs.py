"""One description of a run, shared by the gallery, the Depot and the player.

A demo has a direct run in `outbox/<app>/<demo>/`, watched runs below it in `jobs/<id>/`, and
archived ones in `outbox/_history/`. All three carry a `run.json`; this module reads them the
same way, so a watched run counts as much as any other.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .covers import cover, pictures
from .paths import is_artifact

_OWN = {"run.json", "job.json", "events.jsonl"}


def manifest(run_dir: Path) -> dict:
    try:
        data = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=4096)
def _size(path: str, mtime: float) -> tuple[int, int]:
    """Pixel size, so a page can reserve the right space before the picture loads."""
    if path.endswith(".svg"):
        text = Path(path).read_text(encoding="utf-8", errors="replace")[:4000]
        box = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', text)
        return (round(float(box[1])), round(float(box[2]))) if box else (1600, 1000)
    from PIL import Image

    try:
        with Image.open(path) as im:
            return im.size
    except (OSError, ValueError):
        return 1600, 1000


def _files(run_dir: Path) -> list[str]:
    out = []
    for f in run_dir.rglob("*"):
        rel = f.relative_to(run_dir)
        if rel.parts[0] != "jobs" and f.name not in _OWN and is_artifact(f):
            out.append(rel.as_posix())
    return sorted(out)


def describe(run_dir: Path, app: str, demo: str, run_id: str, base: str) -> dict:
    """What a run did, what it left behind, and the picture that stands for it."""
    seen = manifest(run_dir)
    files = _files(run_dir)
    best = cover(run_dir, app, demo, seen.get("inputs", []))
    picture = None
    if best is not None:
        width, height = _size(str(best), best.stat().st_mtime)
        rel = best.relative_to(run_dir).as_posix()
        picture = {"file": rel, "url": f"{base}/{rel}", "width": width, "height": height}
    return {
        "app": app,
        "demo": demo,
        "run_id": run_id,
        "base": base,
        "started": seen.get("started"),
        "finished": seen.get("finished"),
        "topic": seen.get("topic", ""),
        # None: an older run that never recorded how it ended.
        "success": seen.get("success"),
        "message": seen.get("message", ""),
        "steps": seen.get("steps", []),
        "artifacts": len(files),
        "files": files[:60],
        "images": len(pictures(run_dir)),
        "inputs": seen.get("inputs", []),
        "cover": picture,
    }


def _jobs(demo_dir: Path) -> list[Path]:
    folder = demo_dir / "jobs"
    if not folder.is_dir():
        return []
    return [d for d in sorted(folder.iterdir()) if (d / "run.json").is_file()]


def of_demo(demo_dir: Path, app: str, demo: str, base: str) -> list[dict]:
    """The direct run and the watched runs of one demo folder, newest first."""
    out = []
    if (demo_dir / "run.json").is_file() or _files(demo_dir):
        out.append(describe(demo_dir, app, demo, "direct", base))
    out += [describe(d, app, demo, d.name, f"{base}/jobs/{d.name}") for d in _jobs(demo_dir)]
    return sorted(out, key=lambda r: r["started"] or "", reverse=True)


def _demo_dirs(root: Path):
    if not root.is_dir():
        return
    for app_dir in sorted(root.iterdir()):
        if app_dir.is_dir() and not app_dir.name.startswith("_"):
            for demo_dir in sorted(app_dir.iterdir()):
                if demo_dir.is_dir():
                    yield app_dir.name, demo_dir


def newest(outbox: Path, app: str = "") -> list[dict]:
    """The newest run of every demo."""
    out = []
    for key, demo_dir in _demo_dirs(outbox):
        if app and key != app:
            continue
        found = of_demo(demo_dir, key, demo_dir.name, f"/api/artifacts/{key}/{demo_dir.name}")
        if found:
            out.append({**found[0], "latest": True})
    return sorted(out, key=lambda r: r["started"] or "", reverse=True)


def everything(outbox: Path) -> list[dict]:
    """Every run there is, newest first; `latest` marks the newest of each demo."""
    out = []
    for app, demo_dir in _demo_dirs(outbox):
        found = of_demo(demo_dir, app, demo_dir.name, f"/api/artifacts/{app}/{demo_dir.name}")
        out += [{**run, "latest": i == 0} for i, run in enumerate(found)]
    for app, demo_dir in _demo_dirs(outbox / "_history"):
        demo = demo_dir.name
        for run_dir in sorted(demo_dir.iterdir()):
            if run_dir.is_dir():
                base = f"/api/history/{app}/{demo}/{run_dir.name}"
                for run in of_demo(run_dir, app, demo, base):
                    old = run_dir.name if run["run_id"] == "direct" else run["run_id"]
                    out.append({**run, "run_id": old, "latest": False})
    return sorted(out, key=lambda r: (r["started"] or "", r["app"], r["demo"]), reverse=True)
