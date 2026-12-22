"""Demos that replaced registry entries with nothing behind them (0.5.2).

Nine demos used to report success without starting their app, two of them with invented
measurements. Each recipe here runs the installed engine, checks the answer against something the
bench knows independently where that is possible, and fails when the engine does.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import shutil
import sqlite3
import struct
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .cards import DIM, FAINT, INK, PAPER, Plate, fit, mix, rgb

if TYPE_CHECKING:
    from .recipes import RunCtx

BIG = 2_000_000
GOOD, WRONG, GOLD = (74, 222, 128), (248, 113, 113), (251, 191, 36)


def bad(message: str, res: dict | None = None, kind: str = "bad_output") -> dict:
    res = res or {}
    return {
        "success": False,
        "message": message,
        "error_type": kind,
        "stderr": str(res.get("stderr") or res.get("error") or "")[-600:],
    }


def ask(ctx: RunCtx, argv: list[str]) -> tuple[Any, dict]:
    """Run the app and parse its JSON answer. Returns (data or None, step)."""
    res = ctx.do(argv, keep_stdout=BIG)
    data = None
    if res.get("success"):
        try:
            data = json.loads(res.get("stdout") or "")
        except ValueError:
            data = None
    if isinstance(res.get("stdout"), str):
        res["stdout"] = res["stdout"][:6000]
    return data, res


def report(ctx: RunCtx, title: str, lines: list[str]) -> None:
    ctx.write("report.md", f"# {title}\n\n" + "\n".join(lines) + "\n")


# --------------------------------------------------------------------------- RobotCraft


def robot_scan_and_route(ctx: RunCtx) -> dict | None:
    """Simulated LIDAR sweep plus an A* route through the engine's own floor plan."""
    fp, r0 = ask(ctx, ["floorplan"])
    scan, r1 = ask(ctx, ["lidar-scan", "--rays", "360"])
    plan, r2 = ask(ctx, ["plan-patrol"])
    doors, r3 = ask(ctx, ["doorways"])
    for data, res in ((fp, r0), (scan, r1), (plan, r2), (doors, r3)):
        if not data:
            return bad("RobotCraft did not answer with JSON", res)
    room, hits, route = fp["floorplan"], scan["scan"]["hits"], plan["plan"]
    way = [tuple(p) for p in route["waypoints"]]
    if not route.get("reachable") or len(way) < 2:
        return bad("RobotCraft found no route to the goal", r2, "no_route")
    # Independent check: no waypoint may lie inside a piece of furniture.
    inside = [
        (x, y, o["label"])
        for x, y in way
        for o in room["obstacles"]
        if o["x_min"] < x < o["x_max"] and o["y_min"] < y < o["y_max"]
    ]
    length = sum(math.dist(a, b) for a, b in zip(way, way[1:], strict=False))
    p = Plate(
        "A scan of the flat, and a way through it",
        "RobotCraft: floorplan, lidar-scan, plan-patrol. Simulated; no robot moved.",
        "#5eead4",
    )
    at = fit([(0, 0), (room["width_m"], room["height_m"])], p.box, 6)
    sx, sy = 2.5, 3.7  # lidar-scan's default position
    p.poly([at(h["hit_x"], h["hit_y"]) for h in hits], mix(PAPER, p.hue, 0.13))
    for h in hits[::4]:
        p.line([at(sx, sy), at(h["hit_x"], h["hit_y"])], mix(PAPER, p.hue, 0.22), 1)
    for o in room["obstacles"]:
        a, b = at(o["x_min"], o["y_min"]), at(o["x_max"], o["y_max"])
        p.rect((*a, *b), fill=(38, 42, 50), outline=(84, 90, 102), r=6)
        if b[0] - a[0] > p.width(o["label"], 17) + 10:
            p.text(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), o["label"], 17, DIM, anchor="mm")
    for w in room["walls"]:
        p.line([at(w["x1"], w["y1"]), at(w["x2"], w["y2"])], INK, 6)
    for h in hits:
        p.dot(at(h["hit_x"], h["hit_y"]), 2.4, p.hue)
    p.line([at(*q) for q in way], GOLD, 6)
    p.dot(at(*way[0]), 11, PAPER, GOLD, 4)
    p.dot(at(*way[-1]), 11, GOLD)
    p.dot(at(sx, sy), 9, p.hue)
    p.stats(
        [
            (f"{length:.1f} m", "route"),
            (str(len(hits)), "scan rays"),
            (f"{route['estimated_seconds']:.0f} s", "drive time"),
        ]
    )
    p.save(ctx.run_dir / "scan-and-route.png")
    report(
        ctx,
        "RobotCraft: scan and route",
        [
            f"- Rays: {len(hits)}, surfaces hit: {len({h['surface'] for h in hits})}",
            f"- Route: {len(way)} waypoints, {length:.2f} m measured from them "
            f"(engine says {route['total_distance_m']:.2f} m)",
            f"- Waypoints inside furniture: {len(inside)}",
            *(
                f"- {d['label']}: {d['status']}, {d['margin_m']:.2f} m to spare"
                for d in doors["doorways"]
            ),
        ],
    )
    if inside:
        return bad(f"The route crosses furniture at {inside[0]}", r2, "wrong_result")
    return None


# --------------------------------------------------------------------------- SportsCraft


def _clock(s: float) -> str:
    s = round(s)
    h, m = s // 3600, s % 3600 // 60
    return f"{h}:{m:02d}:{s % 60:02d}" if h else f"{m}:{s % 60:02d}"


def sports_race_curve(ctx: RunCtx) -> dict | None:
    """Predicted times over the standard distances, plus the load of a week's plan."""
    races = [("1500 m", 1500.0), ("5 km", 5000.0), ("10 km", 10000.0), ("Half", 21097.5)]
    races.append(("Marathon", 42195.0))
    got = []
    for label, metres in races:
        data, res = ask(ctx, ["predict", "demo", str(metres)])
        if not data or "predicted_time_seconds" not in data:
            return bad(f"SportsCraft gave no prediction for {label}", res)
        got.append((label, metres, data["predicted_time_seconds"]))
    week, res = ask(ctx, ["trainer-plan", "strength", "gym", "4", "intermediate"])
    if not week or not week.get("days"):
        return bad("SportsCraft gave no training plan", res)
    pace = [t / (m / 1000) for _, m, t in got]  # seconds per km
    p = Plate(
        "What this form is good for on race day",
        "SportsCraft: predict and trainer-plan, on the engine's built-in demo athlete.",
        "#fb923c",
    )
    x0, y0, x1, y1 = 130, 250, 1030, 800
    lo, hi = min(pace) * 0.96, max(pace) * 1.02
    span = math.log(42195 / 1500)
    pts = [
        (
            x0 + (x1 - x0) * math.log(m / 1500) / span,
            y1 - (y1 - y0) * (v - lo) / ((hi - lo) or 1),
        )
        for (_, m, _), v in zip(got, pace, strict=True)
    ]
    p.poly([(pts[0][0], y1), *pts, (pts[-1][0], y1)], mix(PAPER, p.hue, 0.12))
    p.line([(x0 - 50, y1), (x1 + 50, y1)], FAINT, 2)
    p.line(pts, p.hue, 5)
    for (label, _, t), v, (x, y) in zip(got, pace, pts, strict=True):
        p.line([(x, y), (x, y1)], mix(PAPER, p.hue, 0.3), 1.5)
        p.dot((x, y), 9, p.hue)
        p.text((x, y - 70), _clock(t), 27, INK, "bold", "ma")
        p.text((x, y - 36), f"{_clock(v)}/km", 18, DIM, anchor="ma")
        p.text((x, y1 + 14), label, 21, DIM, anchor="ma")
    p.text((1150, 180), "Load per training day (TRIMP)", 21, DIM)
    top = max(d["estimated_trimp"] for d in week["days"])
    for i, d in enumerate(week["days"]):
        y = 230 + i * 142
        p.rect(
            (1150, y, 1150 + 380 * d["estimated_trimp"] / top, y + 54),
            fill=mix(PAPER, p.hue, 0.8),
            r=5,
        )
        p.text((1164, y + 9), f"{d['estimated_trimp']:.0f}", 26, PAPER, "bold")
        p.text((1150, y + 62), f"Day {d['day']}, {d['estimated_minutes']} min", 19, DIM)
    p.save(ctx.run_dir / "race-curve.png")
    slower = pace[-1] > pace[0] * 1.02  # nobody runs a marathon at 1500 m pace
    report(
        ctx,
        "SportsCraft: race predictions",
        [
            "Demo athlete built into the engine, not a real person.",
            "",
            *(f"- {label}: {_clock(t)}" for label, _, t in got),
            f"- The marathon is predicted slower per km than the 1500 m: {slower}",
        ],
    )
    if not slower:
        return bad(
            f"SportsCraft predicts the same pace ({_clock(pace[0])}/km) for 1500 m and a marathon",
            None,
            "wrong_result",
        )
    return None


# --------------------------------------------------------------------------- MakerCraft


def _rosette() -> tuple[str, list[list[tuple[float, float]]]]:
    """An engraving job written by the bench: a rosette and a border, 100 x 100 mm."""
    paths = []
    for petal in range(12):
        a0 = math.pi * petal / 6
        loop = []
        for i in range(121):
            t = math.tau * i / 120
            r = 40 * math.sin(t / 2)
            a = a0 + 0.55 * math.sin(t)
            loop.append((50 + r * math.cos(a), 50 + r * math.sin(a)))
        paths.append(loop)
    for radius in (43.0, 46.0):
        ring = [math.tau * i / 180 for i in range(181)]
        paths.append([(50 + radius * math.cos(a), 50 + radius * math.sin(a)) for a in ring])
    paths.append([(1, 1), (99, 1), (99, 99), (1, 99), (1, 1)])
    out = ["(rosette, written by the demo bench)", "G21", "G90", "M3 S10000", "G0 Z5"]
    for loop in paths:
        out += [f"G0 X{loop[0][0]:.3f} Y{loop[0][1]:.3f}", "G1 Z-0.4 F200"]
        out += [f"G1 X{x:.3f} Y{y:.3f} F900" for x, y in loop[1:]]
        out.append("G0 Z5")
    return "\n".join([*out, "M5", "M30"]) + "\n", paths


def maker_toolpath_check(ctx: RunCtx) -> dict | None:
    """A good engraving job must pass the linter, and a sabotaged copy must not."""
    code, paths = _rosette()
    ctx.write("rosette.gcode", code)
    # Two planted faults: a rapid move down into the stock, and a cut outside the machine.
    broken = code.replace("G1 Z-0.4 F200", "G0 Z-0.4", 1)
    broken = broken.replace("M5\n", "G1 X400 Y50 F900\nM5\n")
    ctx.write("rosette-sabotaged.gcode", broken)
    good, r1 = ask(ctx, ["lint", "rosette.gcode"])
    est, r2 = ask(ctx, ["estimate", "rosette.gcode"])
    evil, r3 = ask(ctx, ["lint", "rosette-sabotaged.gcode"])
    for data, res in ((good, r1), (est, r2), (evil, r3)):
        if not data:
            return bad("MakerCraft did not answer with JSON", res)
    p = Plate(
        "Twelve petals, cleared for cutting",
        "Toolpath drawn from rosette.gcode; verdicts and times from MakerCraft lint and estimate.",
        "#f472b6",
    )
    at = fit([(0, 0), (100, 100)], (70, 150, 840, 910), 0, flip_y=True)
    p.rect((*at(0, 100), *at(100, 0)), fill=(26, 24, 28), r=4)
    for i, loop in enumerate(paths):
        p.line([at(*q) for q in loop], mix(p.hue, (129, 140, 248), i / len(paths)), 2.4)

    def verdict(y: float, name: str, ok: bool) -> None:
        p.text((930, y), name, 26, INK, "mono")
        p.text((930, y + 38), "passes" if ok else "rejected", 46, GOOD if ok else WRONG, "bold")

    verdict(180, "rosette.gcode", good["passes_safety"])
    facts = [
        f"{good['travel_distance_mm'] / 1000:.2f} m of travel, {good['segment_count']} moves",
        f"{est['estimated_minutes']:.1f} minutes on a {est['profile']}",
    ]
    for i, f in enumerate(facts):
        p.text((930, 290 + i * 36), f, 23, DIM)
    p.line([(930, 420), (1530, 420)], FAINT, 2)
    verdict(460, "rosette-sabotaged.gcode", evil["passes_safety"])
    p.text((930, 566), "Two planted faults. The linter reports:", 23, DIM)
    y = 612.0
    for e in evil["errors"][:4]:
        y = p.wrap((930, y), e, 22, 600) + 14
    p.save(ctx.run_dir / "toolpath.png")
    report(
        ctx,
        "MakerCraft: toolpath check",
        [
            f"- rosette.gcode: safe = {good['passes_safety']}, errors: {len(good['errors'])}",
            f"- rosette-sabotaged.gcode: safe = {evil['passes_safety']}",
            *(f"  - {e}" for e in evil["errors"]),
        ],
    )
    if not good["passes_safety"] or evil["passes_safety"] or len(evil["errors"]) < 2:
        return bad(
            "MakerCraft's linter missed a planted fault or rejected the good job",
            r3,
            "wrong_result",
        )
    return None


# --------------------------------------------------------------------------- WriterCraft


def writer_story_arcs(ctx: RunCtx) -> dict | None:
    """The emotional curve of the engine's beat sheets for several genres."""
    genres = [("romance", "#fb7185"), ("thriller", "#fbbf24"), ("scifi", "#38bdf8")]
    title = ctx.topic or "Night Train to Trieste"
    sheets = {}
    for g, _ in genres:
        data, res = ask(ctx, ["beats", "--genre", g, "--title", title])
        if not data or not data.get("beats"):
            return bad(f"WriterCraft gave no beat sheet for {g}", res)
        sheets[g] = data
        ctx.write(f"beats-{g}.json", data)
    p = Plate(
        "Three genres, three ways to break a heart",
        "WriterCraft beats: each point is one scene, its height the engine's emotional valence.",
        "#fbbf24",
    )
    y0, y1 = 190, 830
    p.line([(170, (y0 + y1) / 2), (1360, (y0 + y1) / 2)], FAINT, 2)
    p.text((70, y0 - 14), "hope", 21, DIM)
    p.text((70, y1 - 14), "despair", 21, DIM)
    ends = []
    for g, hue in genres:
        beats = sheets[g]["beats"]
        pts = []
        for i, b in enumerate(beats):
            v = max(-1.0, min(1.0, float(b["emotional_valence"])))
            pts.append((190 + 1130 * i / max(1, len(beats) - 1), y1 - (y1 - y0) * (v + 1) / 2))
        smooth = [pts[0]]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:], strict=False):
            smooth += [
                (xa + (xb - xa) * t / 24, ya + (yb - ya) * (1 - math.cos(math.pi * t / 24)) / 2)
                for t in range(1, 25)
            ]
        p.line(smooth, rgb(hue), 5)
        for q in pts:
            p.dot(q, 8, PAPER, rgb(hue), 4)
        ends.append([pts[-1][1], g, hue])
    ends.sort()
    for i, e in enumerate(ends):
        if i and e[0] - ends[i - 1][0] < 36:
            e[0] = ends[i - 1][0] + 36
        p.text((1350, e[0] - 18), e[1], 27, rgb(e[2]), "bold")
    p.save(ctx.run_dir / "story-arcs.png")
    report(
        ctx,
        "WriterCraft: story arcs",
        [f"- {g}: {len(s['beats'])} beats. {s.get('logline', '')}" for g, s in sheets.items()],
    )
    return None


# --------------------------------------------------------------------------- CoderCraft


def coder_symbols_vs_python(ctx: RunCtx) -> dict | None:
    """CoderCraft's symbol scan of this very package, checked against Python's own parser."""
    files = sorted(Path(__file__).parent.glob("*.py"), key=lambda f: -f.stat().st_size)[:12]
    rows = []
    for f in files:
        data, res = ask(ctx, ["symbols", str(f)])
        if not data or "symbols" not in data:
            return bad(f"CoderCraft returned no symbols for {f.name}", res)
        got = {s["name"] for s in data["symbols"]}
        tree = ast.parse(f.read_text(encoding="utf-8"))
        want = {
            n.name
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
        }
        rows.append((f.name, len(got & want), len(want), sorted(want - got)))
    rows.sort(key=lambda r: -r[2])
    found, total = sum(r[1] for r in rows), sum(r[2] for r in rows)
    share = found / total if total else 0
    p = Plate(
        "Reading its own test bench",
        "CoderCraft symbols on this package's source, checked against Python's ast module.",
        "#60a5fa",
    )
    top = max(r[2] for r in rows) or 1
    for i, (name, ok, want, _) in enumerate(rows):
        y = 176 + i * 59
        p.text((70, y + 5), name, 23, INK, "mono")
        x = 360
        if want:
            p.rect((x, y, x + 1010 * want / top, y + 38), fill=(34, 38, 48), r=4)
        if ok:
            p.rect((x, y, x + 1010 * ok / top, y + 38), fill=mix(PAPER, p.hue, 0.8), r=4)
        p.text((x + 1010 * want / top + 14, y + 5), f"{ok} of {want}", 21, DIM)
    p.stats([(f"{found}", "functions and classes found"), (f"{share:.0%}", "of what Python sees")])
    p.save(ctx.run_dir / "symbols.png")
    report(
        ctx,
        "CoderCraft: symbols against Python's own parser",
        [
            f"- Found {found} of {total} functions and classes ({share:.1%})",
            *(f"- {n}: missed {', '.join(m[:8])}" for n, _, _, m in rows if m),
        ],
    )
    if share < 0.5:
        return bad(f"CoderCraft found only {share:.0%} of the symbols", None, "wrong_result")
    return None


# --------------------------------------------------------------------------- TravelCraft


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la, lb = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin(dl / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def travel_route_map(ctx: RunCtx) -> dict | None:
    """The engine's route through Japan or Austria, its length re-measured from the coordinates."""
    code = "AT" if any(w in ctx.topic.lower() for w in ("austria", "vienna", "wien")) else "JP"
    plan, res = ask(ctx, ["plan", code])
    if not plan or len(plan.get("waypoints", [])) < 2:
        return bad("TravelCraft returned no route", res)
    days, res2 = ask(ctx, ["itinerary", code, "7"])
    if not days:
        return bad("TravelCraft returned no itinerary", res2)
    stops = plan["waypoints"]
    geo = [(w["lat"], w["lon"]) for w in stops]
    km = sum(_km(a, b) for a, b in zip(geo, geo[1:], strict=False))
    said = float(plan["total_distance_km"])
    p = Plate(
        "Japan, stop by stop" if code == "JP" else "Austria, stop by stop",
        "TravelCraft plan. Straight lines between stops; positions from the engine's guide.",
        "#f87171",
    )
    squash = math.cos(math.radians(sum(g[0] for g in geo) / len(geo)))
    xy = [(lon * squash, lat) for lat, lon in geo]
    at = fit(xy, (90, 180, 1090, 880), 30, flip_y=True)
    pts = [at(*q) for q in xy]
    for i, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
        p.line([a, b], mix(p.hue, GOLD, i / max(1, len(pts) - 2)), 4)
    for i, q in enumerate(pts):
        p.dot(q, 17, PAPER, p.hue, 3)
        p.text(q, i + 1, 19, INK, "bold", "mm")
    step = min(76, 700 / len(stops))
    for i, w in enumerate(stops):
        y = 180 + i * step
        p.text((1150, y), i + 1, 21, p.hue, "bold")
        name = w["name"]
        while p.width(name, 21) > 340:
            name = name[:-2].rstrip()
        p.text((1186, y), name, 21, INK)
        if step > 50:
            p.text((1186, y + 27), f"{w.get('year_ad', '')}  {w.get('region', '')}"[:42], 17, DIM)
    p.stats([(f"{km:,.0f} km", "measured here"), (f"{said:,.0f} km", "engine says")])
    p.save(ctx.run_dir / "route.png")
    ctx.write("itinerary.json", days)
    report(
        ctx,
        f"TravelCraft: route {code}",
        [
            f"- Stops: {len(stops)}",
            f"- Distance re-measured from the coordinates: {km:.1f} km, engine: {said:.1f} km",
            f"- Seven-day plan: {len(days.get('days', []))} days",
        ],
    )
    if abs(km - said) > 0.35 * said:
        return bad(
            f"The engine's distance ({said:.0f} km) does not fit its stops ({km:.0f} km)",
            res,
            "wrong_result",
        )
    return None


# --------------------------------------------------------------------------- AppCraft


def app_club_register(ctx: RunCtx) -> dict | None:
    """Generate a club-membership app and open the database it seeded."""
    out = ctx.run_dir / "club-app"
    argv = ["--db", str(ctx.run_dir / "factory.dbcraft"), "init", "RowingClub"]
    made, res = ask(ctx, [*argv, "--blueprint", "club", "--seed", "--out-dir", str(out)])
    if not made or not made.get("success"):
        return bad("AppCraft did not generate the app", res)
    db = out / made["emitted"]["db_file"]
    if not db.is_file():
        return bad(f"AppCraft reported {db.name} but did not write it", res, "missing_file")
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    tables: dict[str, tuple[list[str], int]] = {}
    try:
        for t in made["tables_scaffolded"]:
            cols = [c[1] for c in con.execute(f'PRAGMA table_info("{t}")')]
            rows = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] if cols else 0
            tables[t] = (cols, rows)
    finally:
        con.close()
    missing = [t for t, (cols, _) in tables.items() if not cols]
    p = Plate(
        "One command, a working club register",
        "AppCraft init, club blueprint. Tables, columns and rows read from the database it wrote.",
        "#34d399",
    )
    cw, ch = 450, 345
    for i, (t, (cols, rows)) in enumerate(tables.items()):
        x, y = 70 + i % 3 * (cw + 55), 165 + i // 3 * (ch + 45)
        p.rect((x, y, x + cw, y + ch), fill=(23, 26, 32), outline=FAINT, r=8)
        p.text((x + 22, y + 16), t, 25, p.hue, "bold")
        p.text((x + cw - 22, y + 20), f"{rows} rows", 19, DIM, anchor="ra")
        for j, c in enumerate(cols[:8]):
            p.text((x + 22, y + 64 + j * 33), c, 20, INK, "mono")
        if len(cols) > 8:
            p.text((x + cw - 22, y + ch - 36), f"+{len(cols) - 8} more", 18, DIM, anchor="ra")
    p.save(ctx.run_dir / "schema.png")
    seeded = sum(r for _, r in tables.values())
    report(
        ctx,
        "AppCraft: club register",
        [
            f"- Files written: {', '.join(made['emitted']['files'])}",
            *(f"- {t}: {len(c)} columns, {r} rows" for t, (c, r) in tables.items()),
            f"- Rows found: {seeded}, engine says it seeded {made['sample_records_seeded']}",
        ],
    )
    if missing or not seeded:
        return bad(
            f"The generated database lacks {', '.join(missing) or 'any rows'}", res, "wrong_result"
        )
    return None


# --------------------------------------------------------------------------- Craft Anything


def anything_first_look(ctx: RunCtx) -> dict | None:
    """Triage an unlabelled copy of a program the bench knows, and compare the answers."""
    target = ctx.run_dir / "mystery.bin"
    known = ctx.exe("GridCraft")
    shutil.copyfile(known if known.is_file() else ctx.cli, target)
    raw = target.read_bytes()
    pe = struct.unpack_from("<I", raw, 0x3C)[0]
    code = struct.unpack_from("<H", raw, pe + 4)[0]
    machine = {0x8664: "x86_64", 0xAA64: "aarch64"}.get(code, hex(code))
    digest = hashlib.sha256(raw).hexdigest()
    data, res = ask(ctx, ["triage", str(target)])
    target.unlink()  # a full copy of the program; nobody needs it in the results
    if not data or "result" not in data:
        return bad("Craft Anything returned no triage", res)
    r = data["result"]
    ctx.write("triage.json", data)
    checks = [
        ("Fingerprint", data["subject"].get("sha256") == digest, f"{digest[:24]}..."),
        ("File format", r.get("format") == "pe", r.get("format_name", "?")),
        ("Processor", r.get("architecture") == machine, r.get("architecture", "?")),
    ]
    p = Plate(
        "What is mystery.bin?",
        "Craft Anything triage on a renamed copy of a program; the checks are the bench's own.",
        "#c084fc",
    )
    y = p.wrap((70, 190), r.get("plain_english") or data.get("summary", ""), 38, 1440) + 40
    for label, ok, value in checks:
        p.text((70, y), label, 27, DIM)
        p.text((330, y), value, 27, INK, "mono")
        p.text((980, y), "matches" if ok else "wrong", 27, GOOD if ok else WRONG, "bold")
        y += 54
    y += 30
    for hint in r.get("toolchain_hints", [])[:4]:
        p.text((70, y), hint["label"], 27, p.hue, "bold")
        p.text((640, y + 2), f"{hint['strength']} evidence: {hint['evidence']}", 23, DIM)
        y += 50
    p.save(ctx.run_dir / "first-look.png")
    report(
        ctx,
        "Craft Anything: first look",
        [f"- {c}: {'ok' if ok else 'WRONG'} ({v})" for c, ok, v in checks],
    )
    if not all(ok for _, ok, _ in checks):
        return bad("Craft Anything got a basic fact wrong", res, "wrong_result")
    return None


def anything_pixel_compare(ctx: RunCtx) -> dict | None:
    """Two screens that differ by an exactly known number of pixels: does the engine count them?"""
    from PIL import Image

    src = Path(__file__).parent / "media" / "postapoc-city.jpg"
    if src.is_file():
        before = Image.open(src).convert("RGB").resize((1200, 675))
    else:
        before = Image.radial_gradient("L").resize((1200, 675)).convert("RGB")
    after = before.copy()
    patches = [(140, 90, 180, 120), (610, 330, 240, 90), (930, 520, 130, 100)]
    for x, y, w, h in patches:
        box = (x, y, x + w, y + h)
        after.paste(after.crop(box).point([(v + 128) % 256 for v in range(256)] * 3), box)
    known = sum(w * h for _, _, w, h in patches)
    a, b = ctx.run_dir / "before.png", ctx.run_dir / "after.png"
    before.save(a)
    after.save(b)
    params = ctx.write(
        "compare.json", {"before": {"path": str(a)}, "after": {"path": str(b)}, "tolerance": 0}
    )
    data, res = ask(ctx, ["web-pixels-compare", "--json", f"@{params}"])
    if not data:
        return bad("Craft Anything did not compare the pictures", res)
    r = data.get("result", data)
    names = ("different_pixels", "changed_pixels", "differing_pixels", "pixels_different")
    counted = next((r[k] for k in names if k in r), None)
    if counted is None:
        return bad(f"No pixel count in the answer (fields: {sorted(r)[:14]})", res)
    same = counted == known
    p = Plate(
        "Spot the difference, to the pixel",
        "Craft Anything web-pixels-compare. The bench planted the changes, so it knows the answer.",
        "#c084fc",
    )
    k = 715 / 1200
    for i, im in enumerate((before, after)):
        x0 = 70 + i * 745
        p.im.paste(im.resize((715 * p.S, 402 * p.S)), (x0 * p.S, 170 * p.S))
        for x, y, w, h in patches if i else []:
            p.rect(
                (x0 + x * k, 170 + y * k, x0 + (x + w) * k, 170 + (y + h) * k),
                outline=p.hue,
                w=4,
            )
    for x, label, value, fill in (
        (70, "pixels changed by the bench", f"{known:,}", INK),
        (590, "counted by the engine", f"{counted:,}", p.hue),
        (1110, "verdict", "exact" if same else "off", GOOD if same else WRONG),
    ):
        p.text((x, 640), label, 23, DIM)
        p.text((x, 672), value, 80, fill, "bold")
    p.save(ctx.run_dir / "pixel-compare.png")
    report(
        ctx,
        "Craft Anything: pixel comparison",
        [f"- Changed by the bench: {known}", f"- Counted by the engine: {counted}"],
    )
    if not same:
        return bad(
            f"The engine counted {counted} changed pixels, {known} were planted",
            res,
            "wrong_result",
        )
    return None


REAL = {
    ("robot", "robot-kinematics"): robot_scan_and_route,
    ("sports", "training-load"): sports_race_curve,
    ("maker", "gcode-nesting"): maker_toolpath_check,
    ("writer", "character-graph"): writer_story_arcs,
    ("coder", "ast-refactor"): coder_symbols_vs_python,
    ("travel", "itinerary-opt"): travel_route_map,
    ("app", "build-layout"): app_club_register,
    ("anything", "study-and-spec"): anything_first_look,
    ("anything", "oracle-check"): anything_pixel_compare,
}
