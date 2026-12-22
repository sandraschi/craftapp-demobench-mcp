"""Pictures of engine output that is not a picture: routes, scans, toolpaths, curves.

Some Craft apps answer in JSON. A plate turns that JSON into something you can look at. It only
ever plots numbers the engine returned (or a file the engine wrote) and says so in its caption;
it never fills a gap. A demo whose engine renders its own image does not use this module.
"""

from __future__ import annotations

from pathlib import Path

INK = (236, 232, 224)
DIM = (139, 143, 152)
FAINT = (44, 48, 56)
PAPER = (15, 17, 21)
_FONTS = {
    "regular": ("segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf"),
    "bold": ("seguisb.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"),
    "mono": ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"),
}


def font(size: float, face: str = "regular"):
    from PIL import ImageFont

    for name in _FONTS[face]:
        try:
            return ImageFont.truetype(name, round(size))
        except OSError:
            continue
    return ImageFont.load_default(size)


def rgb(hexcolor: str) -> tuple[int, int, int]:
    h = hexcolor.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: tuple, b: tuple, t: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b, strict=True))  # type: ignore[return-value]


class Plate:
    """A 1600 x 1000 sheet, drawn at double size and scaled down so every line is smooth."""

    W, H, S = 1600, 1000, 2

    def __init__(self, title: str, source: str, hue: str):
        from PIL import Image, ImageDraw

        self.hue = rgb(hue)
        self.im = Image.new("RGB", (self.W * self.S, self.H * self.S), PAPER)
        self.d = ImageDraw.Draw(self.im)
        self.text((70, 56), title, 44, face="bold")
        self.text((70, self.H - 62), source, 21, DIM)
        self.box = (70, 150, self.W - 70, self.H - 100)  # free area for the drawing

    def _p(self, pts):
        return [(x * self.S, y * self.S) for x, y in pts]

    def text(self, at, s, size=24, fill=INK, face="regular", anchor="la"):
        self.d.text(
            (at[0] * self.S, at[1] * self.S),
            str(s),
            font=font(size * self.S, face),
            fill=fill,
            anchor=anchor,
        )

    def width(self, s, size=24, face="regular") -> float:
        return self.d.textlength(str(s), font=font(size * self.S, face)) / self.S

    def wrap(self, at, s, size, width, fill=INK, lead=1.45, face="regular") -> float:
        """Draw wrapped text and return the y below its last line."""
        x, y = at
        row = ""
        for word in str(s).split():
            if row and self.width(f"{row} {word}", size, face) > width:
                self.text((x, y), row, size, fill, face)
                y, row = y + size * lead, ""
            row = f"{row} {word}".strip()
        self.text((x, y), row, size, fill, face)
        return y + size * lead

    def line(self, pts, fill=INK, w=2.0):
        self.d.line(self._p(pts), fill=fill, width=max(1, round(w * self.S)), joint="curve")

    def poly(self, pts, fill):
        self.d.polygon(self._p(pts), fill=fill)

    def rect(self, xy, fill=None, outline=None, w=1.5, r=0.0):
        x0, y0, x1, y1 = (v * self.S for v in xy)
        self.d.rounded_rectangle(
            (x0, y0, x1, y1), r * self.S, fill=fill, outline=outline, width=round(w * self.S)
        )

    def dot(self, at, r=5.0, fill=INK, outline=None, w=2.0):
        x, y = at
        self.d.ellipse(
            [(x - r) * self.S, (y - r) * self.S, (x + r) * self.S, (y + r) * self.S],
            fill=fill,
            outline=outline,
            width=round(w * self.S),
        )

    def stats(self, items: list[tuple[str, str]], y: float = 46):
        """Key figures, right aligned in the title row."""
        x = self.W - 70.0
        for value, label in reversed(items):
            w = max(self.width(value, 34, "bold"), self.width(label, 18))
            self.text((x - w, y), value, 34, self.hue, "bold")
            self.text((x - w, y + 46), label, 18, DIM)
            x -= w + 44

    def save(self, path: Path) -> Path:
        from PIL import Image

        self.im.resize((self.W, self.H), Image.Resampling.LANCZOS).save(path)
        return path


def fit(points, box, pad=0.0, flip_y=False):
    """A function mapping data coordinates into `box`, keeping the aspect ratio."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    bw, bh = box[2] - box[0] - 2 * pad, box[3] - box[1] - 2 * pad
    k = min(bw / ((x1 - x0) or 1), bh / ((y1 - y0) or 1))
    ox = box[0] + pad + (bw - k * (x1 - x0)) / 2
    oy = box[1] + pad + (bh - k * (y1 - y0)) / 2

    def at(x, y):
        return ox + (x - x0) * k, oy + ((y1 - y) if flip_y else (y - y0)) * k

    return at
