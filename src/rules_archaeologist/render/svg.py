"""SVG share card (1200x630): the finding on the terracotta field, the dig section beside it.

Self-contained: Schibsted Grotesk and JetBrains Mono are embedded as data URIs, there are
no external images, and every string is escaped and measured so nothing can overflow.
"""

from __future__ import annotations

from rules_archaeologist import story
from rules_archaeologist import theme as T
from rules_archaeologist.dig import PAPER_PAINT, section
from rules_archaeologist.fmt import esc, join_words, plural
from rules_archaeologist.models import Dig
from rules_archaeologist.textfit import ellipsize, fit_text, wrap_width

W, H, M = 1200, 630, 64
LEFT_W = 500
PIC_X, PIC_W = 616, 520
SUB = "#2B140A"


def _t(x: float, y: float, s: str, size: float, weight: int = 400, fill: str = T.ON_FIELD,
       tracking: float = 0) -> str:
    ls = f' letter-spacing="{tracking}em"' if tracking else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:g}" font-weight="{weight}" '
            f'fill="{fill}"{ls}>{esc(s)}</text>')


def _hero(d: Dig) -> tuple[str, str]:
    """The hero number and the words that follow it."""
    u, n = len(d.undocumented), len(d.rules)
    if not d.files:
        return "0", "files with legacy code"
    if n == 0:
        return "0", "business rules surfaced"
    if u == 0:
        return str(n), plural(n, "business rule", "business rules").split(" ", 1)[1] + ", all written down"
    return str(u), "undocumented business rule" if u == 1 else "undocumented business rules"


def render_svg(d: Dig) -> str:
    num, words = _hero(d)
    out: list[str] = []
    meta = ellipsize(f"Business rules dig of {d.site}", LEFT_W, 22, 700)
    out.append(_t(M, M + 18, meta, 22, 700, SUB))
    hero_size, _ = fit_text(num, LEFT_W, 160, 96, 900)
    hero_y = M + 40 + hero_size * 0.78
    out.append(_t(M - 4, hero_y, num, hero_size, 900, tracking=-0.03))
    size, lines = fit_text(words, LEFT_W, 56, 40, 800, max_lines=2)
    y = hero_y + 16 + size
    for line in lines:
        out.append(_t(M, y, line, size, 800, tracking=-0.02))
        y += size * 1.05
    langs = join_words(story.langs(d)) or "no code"
    sub = (f"{plural(len(d.rules), 'rule')} found in {len(d.files)} files and {d.lines:,} lines of {langs}"
           if d.files else "Point it at a folder of COBOL, PL/SQL, SQL, Java, C#, Python or JS.")
    for i, line in enumerate(wrap_width(sub, LEFT_W, 24, 400, max_lines=2)):
        out.append(_t(M, y + 14 + i * 32, line, 24, 400, SUB))
    # footer lockup
    name, family, repo = T.LOCKUP
    fy = H - 44
    out.append(f'<text x="{M}" y="{fy}" font-size="20" fill="{T.ON_FIELD}"><tspan font-weight="700">{esc(name)}</tspan>'
               f'<tspan fill="{SUB}" dx="12">{esc(family)}</tspan></text>')
    out.append(_t(M, fy + 26, repo, 20, 400, SUB))
    # the dig
    pic, ph = section(d, PIC_W, PAPER_PAINT, "narrow", height=H - 2 * M, tag_h=22, font=13, files=False,
                      compact=True)
    if pic:
        out.append(f'<g transform="translate({PIC_X},{M})"><rect x="0" y="0" width="{PIC_W}" height="{ph:.0f}" '
                   f'fill="{T.STRATA[0]}"/>{pic}</g>')
    label = esc(f"{story.finding(d)}. Dig section with {plural(len(d.rules), 'numbered find')}.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{label}" font-family="{esc(T.SANS)}">'
            f"<title>{esc(story.finding(d))}</title>"
            f"<style>{T.font_face_css(mono=True)}</style>"
            f'<rect width="{W}" height="{H}" fill="{T.TERRACOTTA}"/>' + "".join(out) + "</svg>\n")
