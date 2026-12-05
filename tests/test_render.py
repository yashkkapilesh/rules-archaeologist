import json
import re
import xml.dom.minidom

from helpers import SAMPLE, dig_text
from rules_archaeologist.badge import badge_url
from rules_archaeologist.engine import dig
from rules_archaeologist.render.html import CSP, render_html
from rules_archaeologist.render.jsonout import render_csv, render_json
from rules_archaeologist.render.markdown import render_markdown
from rules_archaeologist.render.svg import render_svg
from rules_archaeologist.render.text import render_text
from rules_archaeologist.textfit import ellipsize, fit_text, text_width

EVIL = "def f(amount):\n    if amount > 5000:\n        raise ValueError('<script>alert(1)</script> & \"x\"')\n"


def test_html_is_self_contained_and_escaped(tmp_path):
    d = dig_text(tmp_path, "e.py", EVIL)
    html = render_html(d)
    assert CSP in html and "<script>" not in html and "&lt;script&gt;" in html
    assert "http://" not in html.replace("http://www.w3.org/2000/svg", "")
    assert "font/woff2;base64" in html


def test_svg_card_well_formed_and_sized(tmp_path):
    d = dig_text(tmp_path, "e.py", EVIL)
    svg = render_svg(d)
    xml.dom.minidom.parseString(svg)
    assert 'width="1200" height="630" viewBox="0 0 1200 630"' in svg and "<script" not in svg


def test_svg_card_sample_parses():
    xml.dom.minidom.parseString(render_svg(dig(SAMPLE)))


def test_empty_dig_renders_everything(tmp_path):
    d = dig(tmp_path)
    for out in (render_html(d), render_svg(d), render_text(d), render_markdown(d), render_json(d)):
        assert out
    assert "No legacy code found" in render_text(d)


def test_text_fits_80_columns():
    out = render_text(dig(SAMPLE))
    assert max(len(line) for line in out.splitlines()) <= 80


def test_text_color_only_when_asked():
    d = dig(SAMPLE)
    assert "\033[" not in render_text(d) and "\033[" in render_text(d, color=True)


def test_json_shape():
    data = json.loads(render_json(dig(SAMPLE)))
    assert data["counts"]["rules"] == len(data["rules"]) and data["rules"][0]["file"]
    assert {"num", "rule", "kind", "confidence", "line", "grid"} <= set(data["rules"][0])


def test_csv_blocks_formulas(tmp_path):
    d = dig_text(tmp_path, "e.py", "def f(x):\n    if x.amount > 5:\n        raise ValueError('=HYPERLINK(1)')\n")
    assert "'=HYPERLINK" in render_csv(d) or "=HYPERLINK" not in render_csv(d)


def test_markdown_has_traceability():
    md = render_markdown(dig(SAMPLE))
    assert "# Business rules catalogue: legacy-bank" in md
    assert re.search(r"`cobol/batch/INTCALC\.cbl:\d+`", md)


def test_badge_url():
    url = badge_url(dig(SAMPLE))
    assert url.startswith("https://img.shields.io/badge/business%20rules-") and "undocumented" in url


def test_textfit():
    assert text_width("abc", 20) > 0
    e = ellipsize("a very long sentence that will not fit", 100, 20)
    assert e.endswith("…") and text_width(e, 20) <= 100
    size, lines = fit_text("undocumented business rules", 300, 56, 30, 800, max_lines=2)
    assert all(text_width(line, size, 800) <= 300 for line in lines)
