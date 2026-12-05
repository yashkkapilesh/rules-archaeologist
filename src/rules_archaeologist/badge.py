"""shields.io static badge: how many rules were dug up and how many are undocumented."""

from __future__ import annotations

from urllib.parse import quote

from rules_archaeologist.models import Dig


def _esc(part: str) -> str:
    return quote(part.replace("-", "--").replace("_", "__"), safe="")


def badge_message(d: Dig) -> str:
    return f"{len(d.rules)} rules · {len(d.undocumented)} undocumented"


def badge_url(d: Dig) -> str:
    color = "C2663B" if d.undocumented else "1F9D55"
    return f"https://img.shields.io/badge/{_esc('business rules')}-{_esc(badge_message(d))}-{color}"


def badge_markdown(d: Dig, link: str = "") -> str:
    img = f"![business rules: {badge_message(d)}]({badge_url(d)})"
    return f"[{img}]({link})" if link else img
