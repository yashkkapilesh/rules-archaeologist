"""The rules catalogue in Markdown: for a wiki, a modernisation backlog or a pull request."""

from __future__ import annotations

from rules_archaeologist import __version__, story
from rules_archaeologist.badge import badge_markdown
from rules_archaeologist.fmt import md
from rules_archaeologist.langs import LANG_NAME
from rules_archaeologist.models import KIND_LABEL, Dig


def _code(text: str) -> str:
    t = " ".join(text.split()).replace("`", "'")
    return f"`{t}`" if t else ""


def render_markdown(d: Dig) -> str:
    out = [f"# Business rules catalogue: {md(d.site)}", "", badge_markdown(d), "",
           f"**{md(story.finding(d))}.** {md(story.context(d))}", ""]
    out += ["| Rules | Undocumented | High confidence | Files | Lines |", "|--:|--:|--:|--:|--:|",
            "| " + " | ".join(md(v) for v, _ in story.figures(d)) + " |", ""]
    if d.strata:
        out += ["## Layers", "", "| Layer | Folder | Language | Lines | Finds | Undocumented |",
                "|--:|---|---|--:|--:|--:|"]
        for s in d.strata:
            und = sum(1 for r in s.rules if not r.documented)
            out.append(f"| {s.no} | `{md(s.name)}` | {md(LANG_NAME.get(s.lang, s.lang))} | "
                       f"{s.lines:,} | {len(s.rules)} | {und} |")
        out.append("")
    for name, rules in d.domains():
        und = sum(1 for r in rules if not r.documented)
        out += [f"## {md(name)}", "", f"{len(rules)} rules, {und} undocumented.", ""]
        for r in rules:
            status = f"written down in {md(r.documented_by)}" if r.documented else "**undocumented**"
            out.append(f"{r.num}. **{md(r.text)}**  ")
            out.append(f"   {md(KIND_LABEL[r.kind])}, {r.level} confidence ({r.confidence:.2f}), "
                       f"{status}. `{md(r.where)}`" + (f" in `{md(r.unit)}`" if r.unit else "")
                       + f", grid {md(r.grid)}, id `{r.rid}`  ")
            out.append(f"   {_code(md(r.code))}")
            if r.entries:
                for k, v in r.entries:
                    out.append(f"   - {md(k)} → {md(v)}")
            out.append("")
    if not d.rules:
        out += ["No business rules found.", ""]
    if d.rewritten_by:
        out += [f"_Sentences rewritten by {md(d.rewritten_by)}; numbers and quoted values were "
                "checked against the templated text._", ""]
    out.append(f"_Generated locally by rules-archaeologist {__version__}. Same code in, same catalogue out._")
    return "\n".join(out) + "\n"
