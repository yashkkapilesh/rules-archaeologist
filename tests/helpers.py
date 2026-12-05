from __future__ import annotations

from pathlib import Path

from rules_archaeologist.engine import dig
from rules_archaeologist.models import Dig

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "legacy-bank"


def dig_text(tmp_path: Path, name: str, text: str, **kw) -> Dig:
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return dig(tmp_path, **kw)


def sentences(d: Dig) -> list[str]:
    return [r.sentence for r in d.rules]
