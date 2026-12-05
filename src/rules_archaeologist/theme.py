"""Shared visual language: the archaeological dig.

Every surface draws from here so they read as one object: the codebase cut open as a dig
section, folders as strata of earth (newest languages near the surface, COBOL at the
bottom), each business rule a numbered find on the excavation grid, and the finds
register below. Terracotta is the field colour.
"""

from __future__ import annotations

import base64
from functools import lru_cache
from importlib import resources

TERRACOTTA = "#C2663B"
TERRACOTTA_DEEP = "#7A3A1F"  # dark-mode field, white text at 8:1
FIND = "#8A3414"  # undocumented find markers (white numbers on it at 7:1)
ON_FIELD = "#111111"  # text on the light terracotta field (AA, 4.7:1)
ON_FIELD_RULE = "#9C4E2A"

PAPER = "#FFFFFF"
INK = "#111111"
INK_2 = "#555555"
RULE = "#E4E4E4"

# Strata, surface to bedrock: flat earth tones that all keep ink text above AA.
STRATA = ("#F6EADF", "#EFDCCB", "#E7CCB4", "#DDBA9C", "#D2A784", "#C6966F", "#BB875F")
STRATA_DARK = ("#2A211C", "#33271F", "#3B2C22", "#443126", "#4D3629", "#563B2C", "#5F402F")
GRID = "#8C6A55"

SANS = ('"Schibsted Grotesk", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, '
        'sans-serif')
MONO = '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'

TOOL = "rules-archaeologist"
REPO = "github.com/yashkkapilesh/rules-archaeologist"
LOCKUP = (TOOL, "Part of the PM tools family", REPO)


@lru_cache(maxsize=4)
def _font_b64(name: str) -> str:
    data = resources.files("rules_archaeologist").joinpath(f"assets/fonts/{name}").read_bytes()
    return base64.b64encode(data).decode("ascii")


def font_face_css(sans: bool = True, mono: bool = False) -> str:
    """``@font-face`` rules with the subset WOFF2 files embedded as data URIs (OFL licensed)."""
    rules = []
    if sans:
        rules.append(
            '@font-face{font-family:"Schibsted Grotesk";font-weight:400 900;font-style:normal;'
            f'font-display:swap;src:url(data:font/woff2;base64,{_font_b64("schibsted-grotesk.woff2")})'
            ' format("woff2")}')
    if mono:
        rules.append(
            '@font-face{font-family:"JetBrains Mono";font-weight:400 700;font-style:normal;'
            f'font-display:swap;src:url(data:font/woff2;base64,{_font_b64("jetbrains-mono.woff2")})'
            ' format("woff2")}')
    return "".join(rules)
