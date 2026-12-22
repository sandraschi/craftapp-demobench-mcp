"""Demos rewritten in 0.5.2 because their output was broken, blank or not worth looking at.

Same rule as everywhere: the engine does the work. Where the bench supplies the input (a house
plan, a brick pattern, a point cloud) the demo text says so.
"""

from __future__ import annotations

import json
import math
import random
import shutil
import struct
from pathlib import Path
from typing import TYPE_CHECKING

from .cards import DIM, FAINT, INK, PAPER, Plate, mix
from .real_demos import ask, bad, report

if TYPE_CHECKING:
    from .recipes import RunCtx

ASSETS = Path(__file__).resolve().parents[2] / "assets"


def pdf_page(ctx: RunCtx, pdf: str, out: str = "cover.png", page: int = 1) -> bool:
    """Let PdfCraft render one page of a document another app wrote."""
    exe = ctx.exe("PdfCraft")
    if not exe.is_file() or not (ctx.run_dir / pdf).is_file():
        return False
    ctx.do_with(exe, ["render", pdf, "--page", str(page), "--out", out])
    return (ctx.run_dir / out).is_file()


# --------------------------------------------------------------------------- CADCraft

ROOMS = (  # name, finish, x, y, width, depth in cm; a small Kyoto-style house, 910 mm module
    ("GENKAN", "stone", 0, 0, 182, 273),
    ("HALL", "cedar", 182, 0, 273, 273),
    ("BATH", "tile", 455, 0, 273, 273),
    ("WASHITSU", "8 tatami", 0, 273, 364, 364),
    ("LIVING", "oak", 364, 273, 364, 364),
)


def _house_plan(title: str) -> list[tuple[str, dict]]:
    def layer(name: str) -> tuple[str, dict]:
        return "layer.current", {"name": name}

    def box(x, y, w, h):
        return "rectang", {"p1": [x, y], "p2": [x + w, y + h]}

    def wall(*pts):
        return "pline", {"vertices": [list(p) for p in pts], "width": 12}

    cmds: list[tuple[str, dict]] = [
        ("layer.new", {"name": n, "color": c, "lineweight": lw})
        for n, c, lw in (
            ("WALL", 7, 0.5),
            ("TATAMI", 3, 0.18),
            ("DOOR", 2, 0.25),
            ("GLASS", 4, 0.35),
            ("FURN", 8, 0.18),
            ("DIM", 4, 0.18),
            ("NOTE", 50, 0.25),
        )
    ]
    cmds.append(("dimstyle", {"name": "PLAN", "DIMTXT": 14, "arrowSize": 9}))
    cmds += [
        layer("WALL"),
        wall((0, 90), (0, 637), (110, 637)),
        wall((254, 637), (460, 637)),
        wall((630, 637), (728, 637), (728, 400)),
        wall((728, 310), (728, 200)),
        wall((728, 90), (728, 0), (0, 0)),
        wall((0, 273), (60, 273)),
        wall((150, 273), (400, 273)),
        wall((490, 273), (728, 273)),
        wall((455, 0), (455, 60)),
        wall((455, 140), (455, 273)),
        wall((364, 273), (364, 330)),
        wall((364, 580), (364, 637)),
    ]
    # Eight mats in the classic layout: no point where four corners meet.
    cmds.append(layer("TATAMI"))
    cmds += [
        box(0, 273, 91, 182),
        box(91, 273, 182, 91),
        box(273, 273, 91, 182),
        box(91, 364, 91, 182),
        box(182, 364, 91, 182),
        box(0, 455, 91, 182),
        box(91, 546, 182, 91),
        box(273, 455, 91, 182),
    ]
    cmds.append(layer("DOOR"))
    for cx, cy, r, a0, a1, leaf in (
        (0, 0, 90, 0, 90, (90, 0)),
        (60, 273, 90, 270, 360, (60, 183)),
        (490, 273, 90, 180, 270, (490, 183)),
        (455, 60, 80, 0, 90, (535, 60)),
    ):
        cmds.append(("arc", {"center": [cx, cy], "radius": r, "start": a0, "end": a1}))
        cmds.append(("line", {"points": [[cx, cy], list(leaf)]}))
    for y0, y1 in ((330, 455), (455, 580)):  # sliding fusuma between the two rooms
        x = 361 if y0 == 330 else 367
        cmds.append(("line", {"points": [[x, y0], [x, y1]]}))
    cmds.append(layer("GLASS"))
    for a, b in (((110, 637), (254, 637)), ((460, 637), (630, 637))):
        for d in (-4, 0, 4):
            cmds.append(("line", {"points": [[a[0], a[1] + d], [b[0], b[1] + d]]}))
    for y0, y1 in ((310, 400), (90, 200)):
        for d in (-4, 0, 4):
            cmds.append(("line", {"points": [[728 + d, y0], [728 + d, y1]]}))
    cmds.append(box(-91, 637, 910, 82))  # engawa, the veranda
    cmds += [("line", {"points": [[-91, 637 + d], [819, 637 + d]]}) for d in (20, 41, 62)]
    cmds.append(layer("FURN"))
    cmds += [
        box(480, 180, 70, 80),
        ("circle", {"center": [610, 110], "radius": 55}),
        box(580, 440, 110, 70),
        ("circle", {"center": [550, 475], "radius": 18}),
        ("circle", {"center": [635, 540], "radius": 18}),
        box(200, 15, 235, 32),
    ]
    cmds.append(layer("NOTE"))
    spots = ((110, 130), (318, 150), (592, 226), (182, 455), (475, 375))
    for (name, finish, *_), at in zip(ROOMS, spots, strict=True):
        cmds.append(("text", {"at": [*at], "text": name, "height": 17, "justify": "MC"}))
        low = [at[0], at[1] - 24]
        cmds.append(("text", {"at": low, "text": finish, "height": 10, "justify": "MC"}))
    cmds.append(("text", {"at": [364, 676], "text": "ENGAWA", "height": 14, "justify": "MC"}))
    cmds += [
        layer("DIM"),
        ("dimlinear", {"p1": [0, 0], "p2": [455, 0], "at": [227, -50]}),
        ("dimlinear", {"p1": [455, 0], "p2": [728, 0], "at": [590, -50]}),
        ("dimlinear", {"p1": [0, 0], "p2": [728, 0], "at": [364, -95]}),
        ("dimlinear", {"p1": [-6, 0], "p2": [-6, 273], "at": [-55, 136]}),
        ("dimlinear", {"p1": [-6, 273], "p2": [-6, 637], "at": [-55, 455]}),
    ]
    # Title block and room schedule
    cmds += [layer("WALL"), box(860, -120, 330, 840)]
    ys = [620, 560] + [560 - 44 * i for i in range(1, 7)]
    cmds += [("line", {"points": [[860, y], [1190, y]]}) for y in ys]
    cmds.append(layer("NOTE"))
    cmds.append(("text", {"at": [880, 660], "text": title[:22], "height": 20}))
    rows = [("ROOM", "FINISH", "m2")]
    rows += [(n, f, f"{w * d / 10000:.1f}") for n, f, _, _, w, d in ROOMS]
    for i, (a, b, c) in enumerate(rows):
        y = 575 - 44 * i - (0 if i == 0 else 1)
        for x, s in ((880, a), (1010, b), (1130, c)):
            cmds.append(("text", {"at": [x, y], "text": s, "height": 13}))
    notes = ("CADCraft demo", "Units: cm", "Module: 910 mm", "Drawn by command")
    for i, s in enumerate(notes):
        cmds.append(("text", {"at": [880, 200 - 40 * i], "text": s, "height": 13}))
    return cmds


def cad_house_plan(ctx: RunCtx) -> dict | None:
    """A dimensioned Japanese house plan, drawn entity by entity through CADCraft commands."""
    from .windows import CADCraftLiveClient, open_file_in_gui

    cmds = _house_plan((ctx.topic or "Machiya, Kyoto").upper())
    if ctx.focus:  # hands-in: draw in the open window as well, slowly enough to follow
        import time

        live = CADCraftLiveClient()
        if live.connect():
            for cid, params in cmds:
                try:
                    live.execute_command(cid, params)
                    time.sleep(0.12)
                except Exception:  # noqa: BLE001 - the headless run below is the demo
                    break
            live.close()
    argv = ["run", "--metric"]
    for cid, params in cmds:
        argv += ["--cmd", f"{cid} {json.dumps(params)}"]
    res = ctx.do([*argv, "--save", "house.dxf", "--export", "house-plan.png"])
    if not res.get("success") or not (ctx.run_dir / "house.dxf").is_file():
        return bad("CADCraft did not draw the plan", res, "engine_error")
    ctx.do(["convert", "house.dxf", "house-plan.pdf"])
    ctx.do(["convert", "house.dxf", "house-plan.svg"])
    ctx.do(["info", "house.dxf"])
    if ctx.focus:
        open_file_in_gui(ctx.cli, ctx.run_dir / "house.dxf")
    return None


# --------------------------------------------------------------------------- MaterialCraft

WALLS = {  # keyword: (name, brick colour, mortar colour, roughness 0..1)
    "marble": ("Marble tiles", (214, 210, 204), (150, 146, 142), 0.22),
    "slate": ("Slate", (74, 82, 92), (44, 46, 50), 0.6),
    "sand": ("Sandstone", (203, 168, 118), (160, 138, 108), 0.85),
    "blue": ("Glazed blue tiles", (38, 92, 150), (206, 202, 192), 0.12),
    "basalt": ("Dark basalt", (52, 52, 56), (30, 30, 32), 0.7),
    "terracotta": ("Terracotta", (206, 112, 66), (196, 170, 138), 0.9),
    "jade": ("Jade glaze", (74, 146, 112), (214, 206, 188), 0.15),
    "brick": ("Vienna brick", (166, 72, 48), (176, 166, 152), 0.82),
}


def _brick_maps(ctx: RunCtx, brick: tuple, mortar: tuple) -> tuple[Path, Path]:
    """Tileable colour and height pictures of a running bond, the input for the material."""
    from PIL import Image, ImageDraw, ImageFilter

    size, rows, cols = 1024, 8, 4
    rnd = random.Random(7)
    tone = [[rnd.uniform(0.74, 1.12) for _ in range(cols)] for _ in range(rows)]
    high = [[rnd.randint(176, 232) for _ in range(cols)] for _ in range(rows)]
    colour, height = Image.new("RGB", (size, size), mortar), Image.new("L", (size, size), 36)
    dc, dh = ImageDraw.Draw(colour), ImageDraw.Draw(height)
    bw, bh = size // cols, size // rows
    for r in range(rows):
        for c in range(-1, cols + 1):
            x, y = c * bw + (bw // 2 if r % 2 else 0), r * bh
            rect = (x + 7, y + 7, x + bw - 7, y + bh - 7)
            k = tone[r][c % cols]
            dc.rounded_rectangle(rect, 11, fill=tuple(min(255, int(v * k)) for v in brick))
            dh.rounded_rectangle(rect, 11, fill=high[r][c % cols])
    grain = Image.effect_noise((size, size), 70).filter(ImageFilter.GaussianBlur(1.3))
    colour = Image.blend(colour, Image.merge("RGB", [grain] * 3), 0.10)
    height = Image.blend(height.filter(ImageFilter.GaussianBlur(3)), grain, 0.10)
    paths = ctx.run_dir / "input-color.png", ctx.run_dir / "input-height.png"
    colour.save(paths[0])
    height.save(paths[1])
    return paths


def material_facade(ctx: RunCtx) -> dict | None:
    """Build a brick material as a node graph, cook its maps and render it on a sphere."""
    topic = ctx.topic.lower()
    name, brick, mortar, rough = next((v for k, v in WALLS.items() if k in topic), WALLS["brick"])
    colour, height = _brick_maps(ctx, brick, mortar)
    ctx.inputs += [colour.name, height.name]
    res = ctx.do(["new", "pbr", "base.sbs", "--name", "Facade"])
    if not res.get("success"):
        return bad("MaterialCraft did not create the graph", res, "engine_error")

    def bitmap(resource: str, y: int, colour_mode: bool) -> dict:
        params = {"resource": resource, "color_mode": colour_mode}
        if colour_mode:
            params["colour_space"] = 0  # sRGB; the default washed the bricks out
        return {"def": "bitmap", "at": [-600, y], "params": params}

    def wire(a: int, b: int) -> dict:
        return {"id": "graph.connect", "params": {"from": a, "to": b, "toPort": "input"}}

    steps = [
        {"id": "file.importBitmap", "params": {"path": str(colour), "name": "color"}},
        {"id": "file.importBitmap", "params": {"path": str(height), "name": "height"}},
        {"id": "graph.node.add", "params": bitmap("color", 0, True)},  # node 13
        {"id": "graph.node.add", "params": bitmap("height", 260, False)},  # node 14
        {
            "id": "graph.node.add",
            "params": {"def": "normal", "at": [-300, 260], "params": {"intensity": 6.0}},
        },  # node 15
        wire(14, 15),
        wire(13, 2),  # basecolor output
        wire(15, 4),  # normal output
        wire(14, 10),  # height output
        {
            "id": "graph.node.param",
            "params": {
                "id": 5,
                "param": "color",
                "value": {"t": "color", "v": [rough, rough, rough, 1.0]},
            },
        },
    ]
    ctx.write("graph.json", {"open": "base.sbs", "steps": steps, "save": "facade.sbs"})
    res = ctx.do(["batch", "graph.json"])
    if not res.get("success") or not (ctx.run_dir / "facade.sbs").is_file():
        return bad("MaterialCraft did not build the graph", res, "engine_error")
    view = ["--hq", "--displacement", "0.05", "--tiling", "2", "--full"]
    ctx.do(["render", "facade.sbs", "facade.png", "--scene", "sphere", "--size", "1280x960", *view])
    ctx.do(["export", "facade.sbs", "textures", "--format", "png", "--size", "1024"])
    report(
        ctx,
        f"MaterialCraft: {name}",
        ["- Colour and height pictures: written by the bench", "- Graph, maps, render: the engine"],
    )
    return None


# --------------------------------------------------------------------------- LightCraft


LOOKS = {  # keyword in the topic: develop settings on top of auto tone
    "daylight": {"light.contrast": 45, "color.vibrance": 40},
    "moody": {"light.exposure": -0.8, "light.contrast": 40, "color.saturation": -25},
    "high contrast": {"light.contrast": 90},
    "pastel": {"light.contrast": -45, "light.exposure": 0.5, "color.saturation": -35},
    "b&w": {"color.saturation": -100, "light.contrast": 30},
    "faded": {"light.contrast": -30, "color.saturation": -20, "light.exposure": 0.25},
    "night": {"light.exposure": -1.4, "light.contrast": 20, "color.saturation": -30},
    "vivid": {"color.vibrance": 70, "color.saturation": 25},
}


def light_develop(ctx: RunCtx) -> dict | None:
    """Develop one picture with auto tone plus a look, and show before and after."""
    from PIL import Image

    src = Path(__file__).parent / "media" / "ruins.jpg"
    if not src.is_file():
        return bad("No picture to develop: assets are missing", None, "needs_input")
    shutil.copyfile(src, ctx.run_dir / "original.jpg")
    ctx.inputs.append("original.jpg")
    look = next((v for k, v in LOOKS.items() if k in ctx.topic.lower()), {"color.vibrance": 45})
    out = (ctx.run_dir / "developed.jpg").as_posix()
    argv = ["run", "--import", "original.jpg", "develop.auto"]
    for control, value in look.items():
        argv += ["develop.set", f"control={control}", f"value={value}"]
    res = ctx.do([*argv, "app.export", f"path={out}", "longEdge=1600"])
    if not (ctx.run_dir / "developed.jpg").is_file():
        return bad("LightCraft exported nothing", res, "engine_error")
    a = Image.open(ctx.run_dir / "original.jpg").convert("RGB")
    b = Image.open(ctx.run_dir / "developed.jpg").convert("RGB")
    a = a.resize(b.size)
    split = b.width // 2
    b.paste(a.crop((0, 0, split, b.height)), (0, 0))
    b.paste(Image.new("RGB", (4, b.height), (255, 255, 255)), (split - 2, 0))
    b.save(ctx.run_dir / "before-after.jpg", quality=92)
    return None


# --------------------------------------------------------------------------- PdfCraft


def pdf_portfolio(ctx: RunCtx) -> dict | None:
    """Combine documents from two other Craft apps into one PDF and prove the page count."""
    design, word = ctx.exe("DesignCraft"), ctx.exe("WordCraft")
    parts: list[str] = []
    if design.is_file():
        ctx.do_with(design, ["run", "--sample", "--export", "magazine.pdf"])
        parts.append("magazine.pdf")
    if word.is_file():
        ctx.write(
            "letter.md",
            f"# {ctx.topic or 'Portfolio'}\n\nDear reader,\n\nthe pages before this one were set "
            "in DesignCraft. This letter was written in WordCraft. PdfCraft bound them into one "
            "file.\n\n## What to look for\n\n- The cover keeps its colours\n- The columns keep "
            "their fonts\n- This page keeps its headings\n",
        )
        ctx.do_with(word, ["convert", "letter.md", "letter.pdf"])
        parts.append("letter.pdf")
    parts = [p for p in parts if (ctx.run_dir / p).is_file()]
    if len(parts) < 2:
        return bad("Needs DesignCraft and WordCraft for the pages", None, "wrappee_missing")
    res = ctx.do(["combine", *parts, "--out", "portfolio.pdf"])
    if not (ctx.run_dir / "portfolio.pdf").is_file():
        return bad("PdfCraft did not combine the files", res, "engine_error")
    pages = []
    for i in range(1, 13):
        out = f"page-{i}.png"
        r = ctx.do(["render", "portfolio.pdf", "--page", str(i), "--out", out]) if i <= 5 else {}
        if not r.get("success"):
            break
        pages.append(ctx.run_dir / out)
    ctx.do(["info", "portfolio.pdf"])
    if len(pages) < 2:
        return bad("PdfCraft rendered no pages", None, "engine_error")
    _spread(pages, ctx.run_dir / "portfolio.png")
    return None


def _spread(pages: list[Path], out: Path) -> None:
    """Pages side by side on a dark table, the first one larger."""
    from PIL import Image

    ims = [Image.open(p).convert("RGB") for p in pages]
    sheet = Image.new("RGB", (1600, 1000), (30, 31, 35))
    big = ims[0].copy()
    big.thumbnail((640, 880), Image.Resampling.LANCZOS)
    sheet.paste(big, (60, (1000 - big.height) // 2))
    x0, w = 60 + big.width + 50, 1600 - 60 - 60 - big.width - 50
    cell = (w - 30) // 2
    for i, im in enumerate(ims[1:5]):
        t = im.copy()
        t.thumbnail((cell, 425), Image.Resampling.LANCZOS)
        sheet.paste(t, (x0 + i % 2 * (cell + 30), 60 + i // 2 * 455))
    sheet.save(out)


# --------------------------------------------------------------------------- DesignCraft


def design_poster_preflight(ctx: RunCtx) -> dict | None:
    """Ask DesignCraft whether the fleet poster is fit for a print shop, next to its own export."""
    poster = ASSETS / "poster" / "craft_mesh_a2_poster.pdf"
    if not poster.is_file():
        return bad("The poster is not part of this install", None, "needs_input")
    shutil.copyfile(poster, ctx.run_dir / "poster.pdf")
    ctx.inputs.append("poster.pdf")
    own = '{"standard": "x4"}'
    ctx.do(["run", "--sample", "--pdf-options", own, "--export", "magazine-x4.pdf"])
    verdicts = {}
    for name in ("poster.pdf", "magazine-x4.pdf"):
        if not (ctx.run_dir / name).is_file():
            continue
        res = ctx.do(["validate-pdf", "--standard", "x4", name], keep_stdout=200_000)
        try:
            verdicts[name] = json.loads(res.get("stdout") or "")
        except ValueError:
            return bad(f"DesignCraft gave no verdict on {name}", res)
        if not res.get("success"):  # exit 1 is how the check says "not valid"
            res["success"] = True
            res["note"] = "exit 1 means the file is not valid PDF/X-4; the check itself worked"
    pdf_page(ctx, "poster.pdf", "poster.png")
    lines = []
    for name, v in verdicts.items():
        lines.append(f"- {name}: {'valid' if v.get('valid') else 'not valid'} PDF/X-4")
        lines += [f"  - {i}" for i in v.get("issues", [])[:6]]
    report(ctx, "DesignCraft: print check", lines)
    return None


# --------------------------------------------------------------------------- SplatCraft


def _galaxy(path: Path, count: int = 40_000, grey: bool = False) -> None:
    """A spiral galaxy as a standard 3D Gaussian splat .ply, so the true splat count is known."""
    rnd = random.Random(42)
    head = ["ply", "format binary_little_endian 1.0", f"element vertex {count}"]
    names = ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2", "opacity"]
    names += ["scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    head += [f"property float {n}" for n in names] + ["end_header\n"]
    body = bytearray()
    for i in range(count):
        core = i < count * 0.22
        if core:
            r = abs(rnd.gauss(0, 0.16))
            a, z = rnd.uniform(0, math.tau), rnd.gauss(0, 0.07)
            col = (1.0, 0.86, 0.62)
        else:
            r = 0.12 + 0.95 * rnd.random() ** 0.8
            a = rnd.randrange(2) * math.pi + 4.6 * r + rnd.gauss(0, 0.20 + 0.10 * r)
            z = rnd.gauss(0, 0.018)
            hot = rnd.random() < 0.07
            col = (
                (1.0, 0.45, 0.62) if hot else mix_f((1.0, 0.85, 0.7), (0.42, 0.62, 1.0), min(1, r))
            )
        dim = rnd.uniform(0.55, 1.0)
        col = tuple(c * dim for c in col)
        if grey:
            g = sum(col) / 3
            col = (g, g, g)
        dc = [(c - 0.5) / 0.28209479 for c in col]
        s = math.log(rnd.uniform(0.0025, 0.0075))
        body += struct.pack(
            "<17f", r * math.cos(a), z, r * math.sin(a), 0, 0, 0, *dc, 1.6, s, s, s, 1, 0, 0, 0
        )
    path.write_bytes("\n".join(head).encode() + bytes(body))


def mix_f(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))


def _splat_view(ctx: RunCtx, name: str, out: str, pitch: int = 28) -> dict:
    argv = ["render", "--input", name, "--output", out, "--width", "1600", "--height", "1000"]
    return ctx.do([*argv, "--yaw-deg", "20", "--pitch-deg", str(pitch), "--overwrite"])


def splat_inspect(ctx: RunCtx) -> dict | None:
    """Count and render a point cloud whose true size the bench knows."""
    _galaxy(ctx.run_dir / "galaxy.ply")
    data, res = ask(ctx, ["inspect", "--path", "galaxy.ply"])
    if not data:
        return bad("SplatCraft did not answer with JSON", res)
    text = json.dumps(data)
    res = _splat_view(ctx, "galaxy.ply", "galaxy.png")
    ctx.write("inspect.json", data)
    if not res.get("success"):
        return bad("SplatCraft did not render the splat", res, "engine_error")
    if "40000" not in text:
        return bad("SplatCraft's count is not the 40000 splats written", res, "wrong_result")
    return None


def splat_convert(ctx: RunCtx) -> dict | None:
    """Squeeze a splat into SPZ, unpack it again and show both."""
    from PIL import Image

    _galaxy(ctx.run_dir / "galaxy.ply")
    ctx.do(["convert", "--input", "galaxy.ply", "--output", "galaxy.spz"])
    if not (ctx.run_dir / "galaxy.spz").is_file():
        return bad("SplatCraft wrote no .spz", None, "engine_error")
    _splat_view(ctx, "galaxy.ply", "before.png")
    _splat_view(ctx, "galaxy.spz", "after.png")
    a, b = (ctx.run_dir / f"galaxy.{x}" for x in ("ply", "spz"))
    big, small = a.stat().st_size, b.stat().st_size
    p = Plate(
        "The same galaxy, a fraction of the file",
        "SplatCraft convert and render. 40,000 splats written by the bench.",
        "#2dd4bf",
    )
    for i, (img, size, kind) in enumerate(
        (("before.png", big, "PLY"), ("after.png", small, "SPZ"))
    ):
        x = 70 + i * 745
        im = Image.open(ctx.run_dir / img).convert("RGB").resize((715 * p.S, 447 * p.S))
        p.im.paste(im, (x * p.S, 160 * p.S))
        p.text((x, 640), kind, 26, DIM, "bold")
        p.text((x, 676), f"{size / 1e6:.2f} MB", 70, p.hue if i else INK, "bold")
        p.rect((x, 790, x + 715, 806), fill=FAINT, r=8)
        p.rect((x, 790, x + max(12, 715 * size / big), 806), fill=p.hue if i else INK, r=8)
    p.stats([(f"{big / small:.1f}x", "smaller")])
    p.save(ctx.run_dir / "size.png")
    return None


# --------------------------------------------------------------------------- DJCraft


def camelot_plate(rows: list[tuple[str, set[str], set[str]]], out: Path) -> None:
    """The wheel as the engine answered it: 24 keys and every compatible pair."""
    import colorsys

    p = Plate(
        "Every key, and where it can go next",
        "DJCraft camelot, asked once per key. Lines join the pairs it calls compatible.",
        "#f0abfc",
    )
    cx, cy = 560, 535

    def spot(key: str, r: float | None = None) -> tuple[float, float]:
        n, letter = int(key[:-1]), key[-1]
        rr = r or (345 if letter == "B" else 215)
        a = math.tau * n / 12 - math.pi / 2
        return cx + rr * math.cos(a), cy + rr * math.sin(a)

    def hue(key: str) -> tuple[int, int, int]:
        c = colorsys.hls_to_rgb(int(key[:-1]) / 12, 0.68 if key[-1] == "B" else 0.55, 0.7)
        return tuple(round(v * 255) for v in c)  # type: ignore[return-value]

    for key, got, _ in rows:
        for other in got - {key}:
            p.line([spot(key), spot(other)], mix(PAPER, hue(key), 0.55), 3)
    for key, _, _ in rows:
        p.dot(spot(key), 40, hue(key), PAPER, 6)
        p.text(spot(key), key, 25, PAPER, "bold", "mm")
    p.text((cx, cy), "A minor, B major", 20, DIM, anchor="mm")
    wrong = sum(got != want for _, got, want in rows)
    x = 1030
    p.text((x, 330), str(len(rows)), 110, p.hue, "bold")
    p.wrap(
        (x, 465),
        "keys checked against the textbook rule: same number or one step round.",
        26,
        480,
        DIM,
    )
    p.text((x, 600), str(wrong), 110, INK, "bold")
    p.text((x, 735), "disagreements", 26, DIM)
    p.save(out)


BETTER = {
    ("cad", "house-plan"): cad_house_plan,
    ("material", "facade-material"): material_facade,
    ("light", "grade-pelican"): light_develop,
    ("pdf", "portfolio"): pdf_portfolio,
    ("design", "fleet-poster-a2"): design_poster_preflight,
    ("splat", "info-inspect"): splat_inspect,
    ("splat", "convert-spz"): splat_convert,
}
