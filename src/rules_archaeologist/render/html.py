"""Self-contained HTML report (no JavaScript, strict CSP, embedded fonts).

Layout: a terracotta band with the finding as the title and the key figures; the dig
section drawn large (strata, excavation grid, numbered finds); then the finds register
grouped by domain, the layers, the kinds of find and how finds are dug up.
"""

from __future__ import annotations

from rules_archaeologist import __version__, story
from rules_archaeologist import theme as T
from rules_archaeologist.badge import badge_markdown
from rules_archaeologist.detectors import CATALOGUE
from rules_archaeologist.dig import CSS_PAINT, section
from rules_archaeologist.fmt import esc, join_words, plural
from rules_archaeologist.langs import LANG_NAME
from rules_archaeologist.models import KIND_LABEL, KINDS, Dig, Rule

from .presentation import enhance_report

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"

LIGHT = {
    "paper": T.PAPER, "ink": T.INK, "ink-2": T.INK_2, "rule": T.RULE, "panel": "#FAF6F2",
    "field": T.TERRACOTTA, "on-field": T.ON_FIELD, "on-field-2": "#2B140A", "field-rule": "#9E4F2B",
    "d-ink": T.INK, "d-ink2": "#4A3426", "d-grid": T.GRID, "d-find": T.FIND, "d-find-ink": "#FFFFFF",
    "d-open": "#FFFFFF", "d-open-ink": T.INK, "d-edge": "#5A3A28", "tag": T.FIND, "focus": T.INK,
    **{f"st{i}": c for i, c in enumerate(T.STRATA)},
}
DARK = {
    "paper": "#121212", "ink": "#F2F2F2", "ink-2": "#B8B8B8", "rule": "#2E2E2E", "panel": "#1A1715",
    "field": T.TERRACOTTA_DEEP, "on-field": "#FFFFFF", "on-field-2": "#F3D9CB", "field-rule": "#A65A37",
    "d-ink": "#F2F2F2", "d-ink2": "#D8C4B6", "d-grid": "#A88A76", "d-find": "#E07A4C",
    "d-find-ink": "#121212", "d-open": "#121212", "d-open-ink": "#F2F2F2", "d-edge": "#0D0907",
    "tag": "#F08A5D", "focus": "#F2F2F2",
    **{f"st{i}": c for i, c in enumerate(T.STRATA_DARK)},
}


def _vars(tokens: dict[str, str]) -> str:
    return ";".join(f"--{k}:{v}" for k, v in tokens.items())


def _css() -> str:
    dark = _vars(DARK)
    return T.font_face_css(mono=True) + f"""
:root{{{_vars(LIGHT)};color-scheme:light}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{{dark};color-scheme:dark}}}}
:root[data-theme=dark]{{{dark};color-scheme:dark}}
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%;text-size-adjust:100%}}
body{{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.55 {T.SANS};-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}}
a:focus-visible{{outline:2px solid var(--focus);outline-offset:2px}}
.mono,code{{font-family:{T.MONO};font-size:13px}}
.wrap{{width:min(1120px,100% - 2*max(5vw,16px));margin-inline:auto}}
.skip{{position:absolute;left:-9999px}}.skip:focus{{left:16px;top:16px;background:var(--paper);padding:8px 12px;z-index:9}}
h1,h2,h3{{margin:0}}
h2{{font-size:24px;line-height:1.25;font-weight:700;letter-spacing:-.01em}}
h3{{font-size:16px;line-height:1.4;font-weight:700}}
p{{margin:0}}
.small{{font-size:13px;line-height:1.5;color:var(--ink-2)}}

/* The band: the finding on terracotta. */
.band{{background:var(--field);color:var(--on-field);padding:40px 0 32px}}
.meta{{font-size:13px;color:var(--on-field-2);overflow-wrap:anywhere}}
h1{{font-size:48px;line-height:1.05;letter-spacing:-.02em;font-weight:800;margin:8px 0 12px;max-width:24ch;text-wrap:balance}}
h1 .sub{{font-weight:700;color:var(--on-field-2)}}
.context{{max-width:68ch}}
.figures{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));margin:24px 0 0;padding:0}}
.figures div{{display:flex;flex-direction:column-reverse;justify-content:flex-end;padding:12px 16px 0 0;margin-right:24px;border-top:1px solid var(--on-field);min-width:0}}
.figures dd{{margin:0;font-size:40px;line-height:1;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}}
.figures dt{{font-size:13px;color:var(--on-field-2);margin-top:8px}}
.figures div:nth-child(2) dd{{font-size:40px}}

/* The dig section. */
.site{{padding:32px 0 0}}
.sitehead{{display:flex;flex-wrap:wrap;gap:8px 32px;align-items:baseline;justify-content:space-between;margin-bottom:16px}}
.legend{{display:flex;flex-wrap:wrap;gap:8px 24px;list-style:none;margin:0;padding:0;font-size:13px;color:var(--ink-2)}}
.legend li{{display:flex;align-items:center;gap:8px}}
.legend i{{display:inline-block;width:22px;height:16px;border-radius:2px}}
.legend .solid{{background:var(--d-find)}}
.legend .open{{background:var(--d-open);box-shadow:inset 0 0 0 1.5px var(--d-open-ink)}}
.dig{{margin:0}}
.dig svg{{display:block;width:100%;height:auto}}
.dig .narrow{{display:none}}
.dig figcaption{{margin-top:12px}}

/* Details on paper. */
main section{{padding:64px 0 0}}
.lead{{max-width:70ch;margin-top:8px;color:var(--ink-2)}}
.domain{{margin-top:40px}}
.domain h3{{font-size:20px;line-height:1.25;display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}}
.domain h3 span{{font-size:13px;font-weight:400;color:var(--ink-2)}}
.scroll{{overflow-x:auto;margin-top:12px}}
table{{border-collapse:collapse;width:100%;font-size:13px;line-height:1.45}}
th{{text-align:left;font-weight:400;color:var(--ink-2);padding:8px 16px 8px 0;border-bottom:1px solid var(--ink);white-space:nowrap}}
td{{padding:12px 16px 12px 0;border-bottom:1px solid var(--rule);vertical-align:top}}
td.r,th.r{{text-align:right;font-variant-numeric:tabular-nums}}
.reg{{table-layout:fixed}}
.reg col.c1{{width:64px}}.reg col.c3{{width:112px}}.reg col.c4{{width:140px}}.reg col.c5{{width:260px}}
.no{{font-weight:800;font-size:16px;font-variant-numeric:tabular-nums;white-space:nowrap}}
.no small{{display:block;font-size:13px;font-weight:400;color:var(--ink-2)}}
.rule{{font-size:16px;line-height:1.45;max-width:62ch}}
.code{{display:block;margin-top:6px;color:var(--ink-2);overflow-wrap:anywhere;font-size:12.5px}}
.entries{{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:2px 16px;font-size:13px}}
.entries li{{border-top:1px solid var(--rule);padding:3px 0;font-variant-numeric:tabular-nums}}
.src{{overflow-wrap:anywhere}}
.src .mono{{display:block}}
.undoc{{color:var(--tag);font-weight:700}}
.conf{{white-space:nowrap}}
.meter{{display:inline-flex;gap:2px;vertical-align:middle;margin-right:6px}}
.meter b{{width:6px;height:12px;background:var(--rule)}}
.meter b.on{{background:var(--ink)}}
.two{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 64px}}
.bar{{display:block;height:8px;background:var(--field);margin-top:6px}}
pre{{overflow-x:auto;background:var(--panel);border:1px solid var(--rule);padding:12px 16px;line-height:1.5;margin:12px 0 0;font-family:{T.MONO};font-size:13px}}
.note{{margin-top:12px;max-width:70ch}}
footer{{margin-top:80px;padding:24px 0 40px;border-top:1px solid var(--rule)}}
.lockup{{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--ink-2)}}
.lockup b{{color:var(--ink);font-weight:700}}
.privacy{{margin-top:8px}}

@media (max-width:860px){{
 h1{{font-size:44px}}
 .figures{{grid-template-columns:repeat(3,minmax(0,1fr));row-gap:20px}}
 .two{{grid-template-columns:minmax(0,1fr)}}
}}
@media (max-width:600px){{
 .band{{padding-top:32px}}
 h1{{font-size:36px}}
 .figures dd,.figures div:nth-child(2) dd{{font-size:36px}}
 .figures div{{margin-right:16px}}
 .dig .wide{{display:none}}.dig .narrow{{display:block}}
 .reg,.reg tbody,.reg tr,.reg td{{display:block;width:100%}}
 .reg colgroup,.reg thead{{display:none}}
 .reg tr{{display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:16px;padding:12px 0;border-bottom:1px solid var(--rule)}}
 .reg td{{border:0;padding:2px 0}}
 .reg td.no{{grid-row:span 4}}
 .reg .rule{{font-size:15px}}
}}
@media (prefers-reduced-motion:reduce){{*{{transition:none!important;animation:none!important}}}}
"""


def _figures(d: Dig) -> str:
    return "".join(f"<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>"
                   for value, label in story.figures(d))


def _meter(r: Rule) -> str:
    n = {"high": 3, "medium": 2, "low": 1}[r.level]
    bars = "".join(f'<b class="{"on" if i < n else ""}"></b>' for i in range(3))
    return (f'<span class="meter" aria-hidden="true">{bars}</span>{esc(r.level.capitalize())} '
            f'<span class="small">{r.confidence:.2f}</span>')


def _row(r: Rule) -> str:
    entries = ""
    if r.entries:
        entries = '<ul class="entries">' + "".join(
            f"<li>{esc(k)} &rarr; {esc(v)}</li>" for k, v in r.entries) + "</ul>"
    written = (f'Written down: {esc(r.documented_by)}' if r.documented
               else '<span class="undoc">Undocumented</span>')
    unit = f'<span class="small">in {esc(r.unit)}</span>' if r.unit else ""
    return (f'<tr id="find-{r.num}"><td class="no">{r.num}<small>{esc(r.grid)}</small></td>'
            f'<td><p class="rule">{esc(r.text)}</p><code class="code">{esc(r.code)}</code>{entries}</td>'
            f"<td>{esc(KIND_LABEL[r.kind])}</td><td class=\"conf\">{_meter(r)}</td>"
            f'<td class="src"><span class="mono">{esc(r.where)}</span>{unit}<br>{written}</td></tr>')


def _register(d: Dig) -> str:
    if not d.rules:
        return '<p class="note">No finds. Try a folder with COBOL, PL/SQL, SQL, Java, C#, Python or JavaScript code, or lower --min-confidence.</p>'
    out = []
    for name, rules in d.domains():
        und = sum(1 for r in rules if not r.documented)
        body = "".join(_row(r) for r in rules)
        out.append(f"""<div class="domain"><h3>{esc(name)} <span>{esc(plural(len(rules), 'find'))}, {und} undocumented</span></h3>
<div class="scroll"><table class="reg"><colgroup><col class="c1"><col><col class="c3"><col class="c4"><col class="c5"></colgroup>
<thead><tr><th>No.</th><th>Rule</th><th>Kind</th><th>Confidence</th><th>Source</th></tr></thead><tbody>{body}</tbody></table></div></div>""")
    return "".join(out)


def _layers(d: Dig) -> str:
    rows = "".join(
        f'<tr><td class="r">{s.no}</td><td><span class="mono">{esc(s.name)}</span></td>'
        f"<td>{esc(', '.join(LANG_NAME.get(x, x) for x in s.langs))}</td><td class=\"r\">{len(s.files)}</td>"
        f'<td class="r">{s.lines:,}</td><td class="r">{len(s.rules)}</td>'
        f'<td class="r">{sum(1 for r in s.rules if not r.documented)}</td></tr>' for s in d.strata)
    return f"""<div class="scroll"><table><thead><tr><th class="r">Layer</th><th>Folder</th><th>Language</th><th class="r">Files</th><th class="r">Lines</th><th class="r">Finds</th><th class="r">Undocumented</th></tr></thead>
<tbody>{rows}</tbody></table></div>"""


def _kinds(d: Dig) -> str:
    counts = [(k, [r for r in d.rules if r.kind == k]) for k in KINDS]
    counts = [(k, rs) for k, rs in counts if rs]
    top = max((len(rs) for _, rs in counts), default=1)
    rows = "".join(
        f'<tr><td>{esc(KIND_LABEL[k])}<span class="bar" style="width:{100 * len(rs) / top:.0f}%"></span></td>'
        f'<td class="r">{len(rs)}</td><td class="r">{sum(1 for r in rs if not r.documented)}</td></tr>'
        for k, rs in sorted(counts, key=lambda kv: -len(kv[1])))
    return f"""<div class="scroll"><table><thead><tr><th>Kind</th><th class="r">Finds</th><th class="r">Undocumented</th></tr></thead>
<tbody>{rows}</tbody></table></div>"""


def _rubric() -> str:
    rows = "".join(f'<tr><td><span class="mono">{esc(k)}</span></td><td>{esc(w)}</td><td>{esc(desc)}</td></tr>'
                   for k, w, desc in CATALOGUE)
    return f"""<div class="scroll"><table><thead><tr><th>Detector</th><th>Looks for</th><th>Records</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="note small">Confidence starts from the kind of find (constraints and validation messages highest, bare fixed numbers lowest), rises when the names carry business words (balance, fee, rate, score, status...) and when the action is clear, and falls for technical names (loop counters, file status, cursors). High is 0.75 or more, medium 0.50 or more. A rule counts as written down when a comment within three lines, or a line of a Markdown or text file in the folder, mentions its constant and one of its business words. Same code in, same catalogue out.</p>"""


@enhance_report
def render_html(d: Dig) -> str:
    head, tail = story.finding_parts(d)
    title = story.finding(d)
    langs = join_words(story.langs(d)) or "no supported languages"
    meta = f"Business rules dig of {d.site}. {langs}."
    wide, wh = section(d, 1120, CSS_PAINT, "wide")
    narrow, nh = section(d, 368, CSS_PAINT, "narrow", tag_h=20, font=12, files=False)
    label = (f"Dig section of {d.site}: {plural(len(d.strata), 'layer')}, "
             f"{plural(len(d.rules), 'numbered find')}, {len(d.undocumented)} undocumented.")
    picture = (f'<figure class="dig"><svg class="wide" viewBox="0 0 1120 {wh:.0f}" role="img" aria-label="{esc(label)}">{wide}</svg>'
               f'<svg class="narrow" viewBox="0 0 368 {nh:.0f}" role="img" aria-label="{esc(label)}">{narrow}</svg>'
               '<figcaption class="small">Folders are layers, newest languages at the surface and the oldest at the bottom. '
               'Each tag is one rule at its place in the layer (file order, then line); the column letter and layer number '
               'are its grid reference in the register below.</figcaption></figure>') if d.strata else (
        '<p class="note">Nothing to draw: no supported source files were found.</p>')
    rewritten = (f'<p class="note small">Rule sentences rewritten by {esc(d.rewritten_by)}; every number '
                 "and quoted value was checked against the templated sentence.</p>") if d.rewritten_by else ""
    warn = ""
    if d.warnings:
        warn = '<ul class="small">' + "".join(f"<li>{esc(w)}</li>" for w in d.warnings) + "</ul>"
    docs = ", ".join(d.docs) if d.docs else "none found"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="color-scheme" content="light dark">
<title>{esc(title)} | rules-archaeologist</title>
<style>{_css()}</style>
</head>
<body>
<a class="skip" href="#register">Skip to the finds register</a>
<header class="band">
<div class="wrap">
<p class="meta">{esc(meta)}</p>
<h1>{esc(head)} <span class="sub">{esc(tail)}</span></h1>
<p class="context">{esc(story.context(d))}</p>
<dl class="figures">{_figures(d)}</dl>
</div>
</header>
<section class="site" aria-labelledby="site-h">
<div class="wrap">
<div class="sitehead"><h2 id="site-h">The dig</h2>
<ul class="legend"><li><i class="solid"></i>Undocumented find</li><li><i class="open"></i>Written down somewhere</li></ul></div>
{picture}
</div>
</section>
<main class="wrap">
<section id="register" aria-labelledby="reg-h">
<h2 id="reg-h">Finds register</h2>
<p class="lead">Every rule in plain English, grouped by business domain, with the code it came from and its file and line. Numbers match the tags in the dig.</p>
{rewritten}
{_register(d)}
</section>
<section aria-labelledby="layers-h">
<div class="two">
<div><h2 id="layers-h">Layers</h2><p class="lead">Each folder is one layer.</p>{_layers(d)}</div>
<div><h2>Kinds of find</h2><p class="lead">What the rules are made of.</p>{_kinds(d)}</div>
</div>
</section>
<section aria-labelledby="how-h">
<h2 id="how-h">How finds are dug up</h2>
<p class="lead">Deterministic detectors read every file with comments set aside. No model is involved unless you ask for one.</p>
{_rubric()}
<p class="note small">Documentation checked: {esc(docs)}.{" Skipped files: " + str(d.skipped) + "." if d.skipped else ""}</p>
{warn}
<h3 style="margin-top:32px">README badge</h3>
<pre>{esc(badge_markdown(d))}</pre>
</section>
</main>
<footer>
<div class="wrap">
<p class="lockup"><b>{esc(T.LOCKUP[0])}</b><span>{esc(T.LOCKUP[1])}</span><a href="https://{esc(T.REPO)}">{esc(T.REPO)}</a></p>
<p class="small privacy">Generated locally by rules-archaeologist {esc(__version__)}. No code left this machine; this file loads nothing remote and runs no scripts.</p>
</div>
</footer>
</body>
</html>
"""
