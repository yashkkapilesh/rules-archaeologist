"""Command line: ``rules-archaeologist dig PATH``, ``demo`` and ``detectors``."""

from __future__ import annotations

import argparse
import os
import sys
from importlib import resources
from pathlib import Path

from rules_archaeologist import __version__, llm
from rules_archaeologist.badge import badge_markdown
from rules_archaeologist.detectors import CATALOGUE
from rules_archaeologist.engine import DigError, dig
from rules_archaeologist.models import Dig
from rules_archaeologist.render.html import render_html
from rules_archaeologist.render.jsonout import render_csv, render_json
from rules_archaeologist.render.markdown import render_markdown
from rules_archaeologist.render.svg import render_svg
from rules_archaeologist.render.text import render_text

FORMATS = ("text", "md", "json", "csv", "html", "svg", "badge")
OUT_FILES = {"report.html": "html", "catalogue.md": "md", "rules.json": "json", "rules.csv": "csv",
             "card.svg": "svg", "badge.md": "badge", "dig.txt": "text"}


def _render(d: Dig, fmt: str, color: bool, limit: int) -> str:
    if fmt == "text":
        return render_text(d, color=color, limit=limit)
    if fmt == "md":
        return render_markdown(d)
    if fmt == "json":
        return render_json(d)
    if fmt == "csv":
        return render_csv(d)
    if fmt == "html":
        return render_html(d)
    if fmt == "svg":
        return render_svg(d)
    return badge_markdown(d) + "\n"


def _add_dig_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("-f", "--format", choices=FORMATS, default="text", help="output format (default: text)")
    p.add_argument("-o", "--output", help="write to this file instead of stdout")
    p.add_argument("--out-dir", help="write every format into this folder (report.html, catalogue.md, "
                   "rules.json, rules.csv, card.svg, badge.md, dig.txt)")
    p.add_argument("--min-confidence", choices=("low", "medium", "high"), default="low",
                   help="drop finds below this confidence (default: low, keep all)")
    p.add_argument("--exclude", action="append", default=[], metavar="TEXT",
                   help="skip files whose path contains TEXT (repeatable)")
    p.add_argument("--site", help="name shown in the report (default: the folder name)")
    p.add_argument("--limit", type=int, default=0, help="terminal only: show at most N finds")
    p.add_argument("--max-undocumented", type=int, default=None, metavar="N",
                   help="exit 1 if more than N rules are undocumented (CI gate)")
    p.add_argument("--no-color", action="store_true", help="plain terminal output")
    p.add_argument("-q", "--quiet", action="store_true", help="print nothing (with --out-dir or -o)")
    g = p.add_argument_group("optional LLM rewrite (off by default, sends rule sentences and code excerpts)")
    g.add_argument("--llm", action="store_true", help="rewrite each rule sentence with a model")
    g.add_argument("--llm-dry-run", action="store_true",
                   help="print the exact payload --llm would send, send nothing")
    g.add_argument("--provider", choices=("auto", "anthropic", "openai", "ollama"), default="auto")
    g.add_argument("--model", help="model name (default: provider default or RULES_ARCHAEOLOGIST_MODEL)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rules-archaeologist",
        description="Dig the business rules out of legacy code (COBOL, PL/SQL, SQL, Java, C#, "
                    "Python, JavaScript) into a plain-English catalogue with file:line traceability.")
    p.add_argument("--version", action="version", version=f"rules-archaeologist {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dig", help="dig a folder or file")
    d.add_argument("path", help="folder or file to dig")
    _add_dig_options(d)
    demo = sub.add_parser("demo", help="dig the bundled legacy bank sample (no key, no network)")
    _add_dig_options(demo)
    sub.add_parser("detectors", help="list the detectors and what they look for")
    return p


def demo_path() -> Path:
    return Path(str(resources.files("rules_archaeologist").joinpath("demo/legacy-bank")))


def _write(path: str, text: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "detectors":
        for name, looks, records in CATALOGUE:
            print(f"{name:<18}{looks}")
            print(f"{'':<18}{records}\n")
        return 0
    path = demo_path() if args.cmd == "demo" else Path(args.path)
    site = args.site or ("legacy-bank" if args.cmd == "demo" else None)
    try:
        d = dig(path, exclude=args.exclude, min_level=args.min_confidence, site=site)
    except DigError as exc:
        print(f"rules-archaeologist: {exc}", file=sys.stderr)
        return 2
    if args.llm_dry_run:
        print(llm.build_prompt(d))
        print("\n(dry run: nothing was sent; with --llm the JSON above is sent to "
              f"{llm.detect_provider(args.provider) or 'the provider you configure'})", file=sys.stderr)
        return 0
    if args.llm:
        try:
            note = llm.rewrite(d, args.provider, args.model)
        except llm.LLMError as exc:
            print(f"rules-archaeologist: {exc}; kept the templated sentences", file=sys.stderr)
        else:
            print(note, file=sys.stderr)
    color = (not args.no_color and not os.environ.get("NO_COLOR") and sys.stdout.isatty()
             and not args.output)
    if args.out_dir:
        for name, fmt in OUT_FILES.items():
            _write(os.path.join(args.out_dir, name), _render(d, fmt, False, 0))
        if not args.quiet:
            print(f"wrote {len(OUT_FILES)} files to {args.out_dir}/ "
                  f"({len(d.rules)} rules, {len(d.undocumented)} undocumented)")
    if args.output:
        _write(args.output, _render(d, args.format, False, args.limit))
    elif not args.out_dir and not args.quiet:
        sys.stdout.write(_render(d, args.format, color, args.limit))
    if args.max_undocumented is not None and len(d.undocumented) > args.max_undocumented:
        print(f"rules-archaeologist: {len(d.undocumented)} undocumented rules, more than "
              f"--max-undocumented {args.max_undocumented}", file=sys.stderr)
        return 1
    return 0
