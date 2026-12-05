"""The signature picture: the codebase as a dig section.

Folders are strata of earth (newest languages at the surface, the oldest at the bottom),
each drawn as a flat band with a gently uneven boundary. The excavation grid runs over the
whole section with lettered columns; every business rule is a numbered find tag placed at
its position in the layer (file order, then line). Undocumented finds are solid; finds
that are written down somewhere are open tags.

The same drawing serves the HTML report (wide and phone layouts) and the share card, so
paint is passed in: plain colours for standalone SVG, ``var(--x)`` for the themed report.
"""

from __future__ import annotations

import hashlib
import itertools
import math
from dataclasses import dataclass

from rules_archaeologist import theme as T
from rules_archaeologist.engine import GRID_COLS
from rules_archaeologist.fmt import esc, plural
from rules_archaeologist.langs import LANG_NAME
from rules_archaeologist.models import Dig, Rule, Stratum
from rules_archaeologist.textfit import ellipsize, text_width

PAPER_PAINT = {
    "ink": T.INK, "ink2": "#4A3426", "grid": T.GRID, "find": T.FIND, "find-ink": "#FFFFFF",
    "open": "#FFFFFF", "open-ink": T.INK, "edge": "#5A3A28", "strata": T.STRATA, "head": T.INK_2,
}
CSS_PAINT = {
    "ink": "var(--d-ink)", "ink2": "var(--d-ink2)", "grid": "var(--d-grid)", "find": "var(--d-find)",
    "find-ink": "var(--d-find-ink)", "open": "var(--d-open)", "open-ink": "var(--d-open-ink)",
    "edge": "var(--d-edge)", "strata": tuple(f"var(--st{i})" for i in range(len(T.STRATA))),
    "head": "var(--ink-2)",
}


@dataclass
class Placed:
    rule: Rule
    x: float
    lane: int
    w: float


@dataclass
class Layout:
    stratum: Stratum
    placed: list[Placed]
    lanes: int


def _place(s: Stratum, x0: float, width: float, tag_h: float, font: float) -> Layout:
    """Greedy lanes: each find goes in the first lane where it does not touch a neighbour."""
    lane_end: list[float] = []
    placed: list[Placed] = []
    gap = 3
    for r in sorted(s.rules, key=lambda r: (r.x, r.num)):
        w = max(tag_h * 1.25, text_width(str(r.num), font, 700) + font * 0.9)
        x = min(max(x0 + r.x * width - w / 2, x0), x0 + width - w)
        for i, end in enumerate(lane_end):
            if x >= end + gap:
                lane_end[i] = x + w
                placed.append(Placed(r, x, i, w))
                break
        else:
            lane_end.append(x + w)
            placed.append(Placed(r, x, len(lane_end) - 1, w))
    return Layout(s, placed, max(len(lane_end), 1))


def _wave(seed: str, x0: float, x1: float, y: float, amp: float) -> str:
    """A gently uneven boundary between strata, deterministic per layer name."""
    h = hashlib.sha1(seed.encode()).digest()
    pts = []
    n = 12
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        off = (h[i % len(h)] / 255 - 0.5) * 2 * amp
        off += math.sin(i * 1.3 + h[0] / 40) * amp * 0.4
        pts.append((x, y + (0 if i in (0, n) else off)))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in itertools.pairwise(pts):
        mx = (ax + bx) / 2
        d += f" Q{ax:.1f},{ay:.1f} {mx:.1f},{(ay + by) / 2:.1f}"
    d += f" L{pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    return d


def _t(x: float, y: float, s: str, size: float, weight: int, paint: str, anchor: str = "start",
       mono: bool = False) -> str:
    fam = f' font-family="{esc(T.MONO)}"' if mono else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:g}" font-weight="{weight}" '
            f'style="fill:{paint}"{fam}{a}>{esc(s)}</text>')


def section(d: Dig, width: float, paint: dict, mode: str = "wide", height: float | None = None,
            tag_h: float = 22, font: float = 13, labels: bool = True, files: bool = True,
            head: bool = True, compact: bool = False) -> tuple[str, float]:
    """Draw the dig section. Returns (svg elements, total height).

    ``mode`` "wide" puts each layer's label on the left; "narrow" puts it above the finds.
    With ``height`` the strata stretch (and tags shrink if needed) to fill exactly that height.
    """
    strata = d.strata
    if not strata:
        return "", 0
    label_w = 0.0 if mode == "narrow" or not labels else min(250.0, width * 0.24)
    pad = 12.0
    x0 = label_w + pad
    pw = width - x0 - pad
    head_h = 24.0 if head else 0.0
    label_h = (24.0 if compact else 44.0) if (mode == "narrow" and labels) else 0.0
    file_h = 22.0 if files else 6.0
    min_band = 70.0 if mode == "wide" and labels else 28.0

    def measure(th: float, fs: float) -> tuple[list[Layout], list[float]]:
        lays = [_place(s, x0, pw, th, fs) for s in strata]
        hs = [max(min_band, label_h + 10 + lay.lanes * (th + 4) + file_h) for lay in lays]
        return lays, hs

    th, fs = tag_h, font
    lays, hs = measure(th, fs)
    if height is not None:
        avail = height - head_h
        while sum(hs) > avail and th > 16:
            th, fs = th - 2, max(fs - 1, 8)
            lays, hs = measure(th, fs)
        if sum(hs) < avail:  # stretch the layers to fill the box, thicker layers more
            extra = avail - sum(hs)
            weights = [math.sqrt(max(s.lines, 1)) for s in strata]
            tot = sum(weights)
            hs = [h + extra * w / tot for h, w in zip(hs, weights, strict=False)]
        elif sum(hs) > avail:
            scale = avail / sum(hs)
            hs = [h * scale for h in hs]
    total = head_h + sum(hs)
    out: list[str] = []
    st = paint["strata"]
    ys = [head_h]
    for h in hs:
        ys.append(ys[-1] + h)
    # bands, deepest first so each upper band's uneven lower edge sits on top
    for i in range(len(strata) - 1, -1, -1):
        y_top, y_bot = ys[i], ys[i + 1]
        fill = st[min(i, len(st) - 1)] if len(strata) <= len(st) else st[
            round(i * (len(st) - 1) / max(len(strata) - 1, 1))]
        if i == 0:
            top = f"M0,{y_top:.1f} L{width:.1f},{y_top:.1f}"
        else:
            top = _wave(strata[i].name, 0, width, y_top, min(4.0, hs[i] * 0.05))
        out.append(f'<path d="{top} L{width:.1f},{y_bot:.1f} L0,{y_bot:.1f} Z" style="fill:{fill}"/>')
        if i:
            out.append(f'<path d="{top}" style="fill:none;stroke:{paint["edge"]};stroke-opacity:.45" '
                       'stroke-width="1"/>')
    out.append(f'<line x1="0" y1="{head_h:.1f}" x2="{width:.1f}" y2="{head_h:.1f}" '
               f'style="stroke:{paint["ink"]}" stroke-width="2"/>')
    # excavation grid: lettered columns over the plot area
    cols = len(GRID_COLS)
    for c in range(cols + 1):
        gx = x0 + pw * c / cols
        out.append(f'<line x1="{gx:.1f}" y1="{head_h:.1f}" x2="{gx:.1f}" y2="{total:.1f}" '
                   f'style="stroke:{paint["grid"]}" stroke-opacity=".5" stroke-width="1" '
                   'stroke-dasharray="2 4"/>')
        if head and c < cols:
            out.append(_t(gx + pw / cols / 2, head_h - 8, GRID_COLS[c], 13 if fs > 10 else 11, 700,
                          paint["head"], "middle"))
    if head and label_w:
        out.append(_t(0, head_h - 8, "Layer", 13, 700, paint["head"]))
    for i, (lay, s) in enumerate(zip(lays, strata, strict=False)):
        y_top, y_bot = ys[i], ys[i + 1]
        if labels:
            lang = LANG_NAME.get(s.lang, s.lang)
            meta = f"{lang}, {s.lines:,} lines, {plural(len(s.rules), 'find')}"
            if mode == "wide":
                ly = y_top + 24
                out.append(_t(pad, ly, f"{s.no}", 13, 700, paint["ink"]))
                name = ellipsize(s.name, label_w - pad - 30, 13, 700)
                out.append(_t(pad + 22, ly, name, 13, 700, paint["ink"], mono=True))
                out.append(_t(pad + 22, ly + 19, ellipsize(meta, label_w - pad - 26, 13, 400), 13, 400,
                              paint["ink2"]))
            else:
                ly = y_top + 20
                out.append(_t(pad, ly, f"{s.no}  {ellipsize(s.name, width - 2 * pad - 24, 13, 700)}",
                              13, 700, paint["ink"], mono=True))
                if not compact:
                    out.append(_t(pad, ly + 18, ellipsize(meta, width - 2 * pad, 13, 400), 13, 400,
                                  paint["ink2"]))
        # file boundaries along the bottom of the band
        if files:
            off = 0
            for f in s.files:
                fx = x0 + pw * off / max(s.lines, 1)
                seg = pw * f.n_lines / max(s.lines, 1)
                out.append(f'<line x1="{fx:.1f}" y1="{y_bot - 14:.1f}" x2="{fx:.1f}" y2="{y_bot:.1f}" '
                           f'style="stroke:{paint["ink"]}" stroke-width="1.5"/>')
                fname = f.rel.rsplit("/", 1)[-1]
                if seg > 60:
                    out.append(_t(fx + 5, y_bot - 5, ellipsize(fname, seg - 10, 11, 400), 11, 400,
                                  paint["ink2"], mono=True))
                off += f.n_lines
        lane_top = y_top + label_h + 8
        avail = (y_bot - file_h - (6 if compact else 0)) - lane_top
        step = min(th + 4, avail / max(lay.lanes, 1))
        block = step * (lay.lanes - 1) + th
        start = lane_top + max(0.0, (avail - block) / 2)
        for p in lay.placed:
            ty = start + p.lane * step
            r = p.rule
            solid = not r.documented
            fill = paint["find"] if solid else paint["open"]
            ink = paint["find-ink"] if solid else paint["open-ink"]
            stroke = "" if solid else f';stroke:{paint["open-ink"]};stroke-width:1.5'
            title = f"No. {r.num}, {r.grid}: {r.text}"
            out.append(f'<g><title>{esc(title)}</title><rect x="{p.x:.1f}" y="{ty:.1f}" width="{p.w:.1f}" '
                       f'height="{th:.1f}" rx="2" style="fill:{fill}{stroke}"/>')
            out.append(_t(p.x + p.w / 2, ty + th / 2 + fs * 0.36, str(r.num), fs, 700, ink, "middle") + "</g>")
    return "".join(out), total
