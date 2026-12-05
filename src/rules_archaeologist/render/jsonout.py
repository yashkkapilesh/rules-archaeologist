"""Machine-readable output: JSON and CSV."""

from __future__ import annotations

import csv
import io
import json

from rules_archaeologist import __version__, story
from rules_archaeologist.badge import badge_url
from rules_archaeologist.models import KIND_LABEL, Dig, Rule


def rule_dict(r: Rule) -> dict:
    return {
        "num": r.num, "id": r.rid, "rule": r.text, "templated": r.sentence, "kind": r.kind,
        "kind_label": KIND_LABEL[r.kind], "domain": r.domain, "confidence": r.confidence,
        "level": r.level, "documented": r.documented, "documented_by": r.documented_by,
        "file": r.file, "line": r.line, "unit": r.unit, "language": r.lang, "layer": r.stratum_no,
        "grid": r.grid, "subject": r.subject, "condition": r.condition, "action": r.action,
        "constants": r.constants, "message": r.message,
        "entries": [{"when": k, "then": v} for k, v in r.entries], "code": r.code,
    }


def to_dict(d: Dig) -> dict:
    return {
        "tool": "rules-archaeologist", "version": __version__, "site": d.site,
        "finding": story.finding(d), "context": story.context(d),
        "counts": {"rules": len(d.rules), "undocumented": len(d.undocumented),
                   "high": d.count_level("high"), "medium": d.count_level("medium"),
                   "low": d.count_level("low"), "files": len(d.files), "lines": d.lines,
                   "skipped": d.skipped},
        "min_confidence": d.min_level,
        "layers": [{"no": s.no, "folder": s.name, "language": s.lang, "languages": s.langs,
                    "files": [f.rel for f in s.files], "lines": s.lines, "finds": len(s.rules)}
                   for s in d.strata],
        "domains": {name: [r.num for r in rules] for name, rules in d.domains()},
        "docs": d.docs, "rules": [rule_dict(r) for r in d.rules], "warnings": d.warnings,
        "rewritten_by": d.rewritten_by, "badge": badge_url(d),
    }


def render_json(d: Dig) -> str:
    return json.dumps(to_dict(d), ensure_ascii=False, indent=2) + "\n"


CSV_FIELDS = ("num", "id", "domain", "kind", "rule", "confidence", "level", "documented",
              "file", "line", "unit", "grid", "code")


def _cell(v: object) -> str:
    s = str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s  # no spreadsheet formulas


def render_csv(d: Dig) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_FIELDS)
    for r in d.rules:
        row = rule_dict(r)
        w.writerow([_cell(row[k]) for k in CSV_FIELDS])
    return buf.getvalue()
