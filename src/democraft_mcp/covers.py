"""Which picture stands for a run.

The gallery used to take the largest file, which put a page of body text and a photo's source
image on the front page. A demo names its best picture here; anything else gets the most
detailed one that is not an input or an intermediate frame.
"""

from __future__ import annotations

from collections.abc import Iterable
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
        if f.suffix.lower() in SUFFIXES
        and f.relative_to(run_dir).parts[0] != "jobs"  # watched runs are runs of their own
        and f.is_file()
        and 500 < f.stat().st_size < 12_000_000
    ]


def trim(path: Path, pad: float = 0.05) -> None:
    """Crop a rendered page to what is printed on it, so a table is not a stamp on a white sheet."""
    from PIL import Image, ImageChops

    with Image.open(path) as im:
        page = im.convert("RGB")
    ground = Image.new("RGB", page.size, page.getpixel((2, 2)))
    ink = ImageChops.difference(page, ground).convert("L")
    ink = ink.point([255 if v > 10 else 0 for v in range(256)])
    box = ink.getbbox()
    if box is None:
        return
    gap = round(page.width * pad)
    left, top = max(0, box[0] - gap), max(0, box[1] - gap)
    right, bottom = min(page.width, box[2] + gap), min(page.height, box[3] + gap)
    # A two-line page would become a ribbon; keep some height.
    bottom = min(page.height, max(bottom, top + (right - left) * 2 // 5))
    page.crop((left, top, right, bottom)).save(path)


def scaled_pair(before: Path, after: Path, out: Path) -> None:
    """Two renders of one page, cut to the same area so a change in type size shows."""
    from PIL import Image

    if not (before.is_file() and after.is_file()):
        return
    parts = []
    for page in (before, after):
        with Image.open(page) as im:
            copy = out.with_name(f"half-{page.name}")
            im.convert("RGB").crop((0, 0, im.width, im.height * 2 // 5)).save(copy)
            parts.append(copy)
    side_by_side(parts, out)
    for part in parts:
        part.unlink()


def side_by_side(pages: list[Path], out: Path, gap: int = 36) -> None:
    """Rendered pages next to each other on a dark table."""
    from PIL import Image

    sheets = []
    for page in pages:
        with Image.open(page) as im:
            sheets.append(im.convert("RGB"))
    height = max(s.height for s in sheets)
    width = sum(s.width for s in sheets) + gap * (len(sheets) + 1)
    table = Image.new("RGB", (width, height + 2 * gap), (15, 17, 21))
    x = gap
    for s in sheets:
        table.paste(s, (x, gap))
        x += s.width + gap
    table.save(out)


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


def cover(run_dir: Path, app: str, demo: str = "", inputs: Iterable[str] = ()) -> Path | None:
    """The picture for a run. What went in is never shown as what came out."""
    given = {run_dir / name for name in inputs}
    for name in ("cover.png", *BEST.get((app, demo or run_dir.name), ())):
        if (run_dir / name).is_file():
            return run_dir / name
    found = [f for f in pictures(run_dir) if f not in given and not f.name.lower().startswith(_NOT)]
    if not found:
        return None
    best = max(found, key=lambda f: _detail(str(f), f.stat().st_mtime))
    return best if _detail(str(best), best.stat().st_mtime) > 4 else None
