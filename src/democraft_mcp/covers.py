"""Which picture stands for a run.

The gallery used to take the largest file, which put a page of body text and a photo's source
image on the front page. A demo names its best picture here; anything else gets the most
detailed one that is not an input or an intermediate frame.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
_NOT = ("input-", "source", "original", "diff", "tr1-t", "tr2-t", "before.", "mask")

BEST: dict[tuple[str, str], tuple[str, ...]] = {
    ("deck", "pitch-deck"): ("slides/slide-01.png",),
    ("deck", "transition-reel"): ("slides/slide-02.png", "transitions.gif"),
    ("design", "print-spread"): ("pages/page-001.png",),
    ("design", "fleet-poster-a2"): ("poster.png",),
    ("film", "timeline-cut"): ("transition.png",),
    ("light", "grade-pelican"): ("before-after.jpg",),
    ("material", "facade-material"): ("facade.png",),
    ("pdf", "portfolio"): ("portfolio.png",),
    ("photo", "lighthouse-live"): ("frame-13.png",),
    ("solid", "enclosure-fit"): ("enclosure-xray.png",),
    ("solid", "parametric-bracket"): ("bracket-long.png",),
    ("sound", "melody-vst3"): ("waveform.png",),
    ("splat", "convert-spz"): ("size.png",),
    ("splat", "info-inspect"): ("galaxy.png",),
    ("vector", "cleanup-pass"): ("after.png",),
    ("anything", "oracle-check"): ("pixel-compare.png",),
}


def pictures(run_dir: Path) -> list[Path]:
    return [
        f
        for f in sorted(run_dir.rglob("*"))
        if f.suffix.lower() in SUFFIXES and f.is_file() and 500 < f.stat().st_size < 12_000_000
    ]


@lru_cache(maxsize=2048)
def _detail(path: str, mtime: float) -> float:
    """How much there is to see, 0 for a blank page."""
    if path.endswith(".svg"):
        return 15.0
    from PIL import Image, ImageStat

    try:
        with Image.open(path) as im:
            small = im.convert("RGB")
            small.thumbnail((160, 160))
            return sum(ImageStat.Stat(small).stddev) / 3
    except (OSError, ValueError):
        return 0.0


def cover(run_dir: Path, app: str) -> Path | None:
    for name in ("cover.png", *BEST.get((app, run_dir.name), ())):
        if (run_dir / name).is_file():
            return run_dir / name
    found = [f for f in pictures(run_dir) if not f.name.lower().startswith(_NOT)]
    if not found:
        return None
    best = max(found, key=lambda f: _detail(str(f), f.stat().st_mtime))
    return best if _detail(str(best), best.stat().st_mtime) > 4 else None
