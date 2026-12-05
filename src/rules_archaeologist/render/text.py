"""Terminal output: the finding in bold, the layers as aligned rows, then the finds register.

Fits 80 columns. Colour only when asked (``color=True``; the CLI turns it off for pipes and
``NO_COLOR``): the hero count in terracotta, the finding in bold, nothing else.
"""

from __future__ import annotations

import textwrap

from rules_archaeologist import story
from rules_archaeologist.fmt import truncate
from rules_archaeologist.langs import LANG_NAME
from rules_archaeologist.models import Dig

WIDTH = 80
TERRA = "38;2;194;102;59"


def _wrap(text: str, width: int, indent: str = "", hang: str = "") -> list[str]:
    return textwrap.wrap(" ".join(text.split()), width, initial_indent=indent,
                         subsequent_indent=hang or indent, break_long_words=True,
                         break_on_hyphens=False) or [indent]


def render_text(d: Dig, color: bool = False, limit: int = 0) -> str:
    def sgr(code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if color else text

    head = f"rules-archaeologist  {d.site}  {', '.join(story.langs(d))}"
    lines = [head if len(head) <= WIDTH else truncate(head, WIDTH), ""]
    head_txt, tail = story.finding_parts(d)
    u = str(len(d.undocumented))
    first = _wrap(f"{head_txt} {tail}", WIDTH)
    lines.extend(sgr("1", ln).replace(u, sgr(f"1;{TERRA}", u), 1) if color and i == 0 else sgr("1", ln)
                 for i, ln in enumerate(first))
    lines.extend(_wrap(story.context(d), WIDTH))
    lines.append("")
    if d.strata:
        lines.append(f"  {'Layer':<6}{'Folder':<34}{'Language':<12}{'Lines':>8}{'Finds':>7}{'Undoc':>7}")
        for s in d.strata:
            und = sum(1 for r in s.rules if not r.documented)
            lines.append(f"  {s.no:<6}{truncate(s.name, 32):<34}{LANG_NAME.get(s.lang, s.lang):<12}"
                         f"{s.lines:>8,}{len(s.rules):>7}{und:>7}")
        lines.append("")
    shown = 0
    for name, rules in d.domains():
        lines.append(sgr("1", name) + f"  ({len(rules)})")
        for r in rules:
            if limit and shown >= limit:
                break
            mark = " " if r.documented else "*"
            tag = f"{r.num:>4}{mark}{r.grid:<4}"
            lines.extend(_wrap(r.text, WIDTH, f"  {tag} ", " " * 12))
            meta = f"{r.where}  {r.level}  {r.kind}"
            lines.append(" " * 12 + (meta if len(meta) <= WIDTH - 12 else truncate(meta, WIDTH - 12)))
            shown += 1
        lines.append("")
        if limit and shown >= limit:
            rest = len(d.rules) - shown
            if rest > 0:
                lines.append(f"  ...and {rest} more. Use --out-dir for the full catalogue.")
                lines.append("")
            break
    if d.rules:
        lines.append("  * undocumented: no nearby comment or document mentions it")
    for w in d.warnings:
        lines.extend(_wrap("note: " + w, WIDTH))
    if d.rewritten_by:
        lines.extend(_wrap(f"Sentences rewritten by {d.rewritten_by}; numbers and quoted values "
                           "verified against the templated text.", WIDTH))
    return "\n".join(lines).rstrip() + "\n"
