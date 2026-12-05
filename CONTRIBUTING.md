# Contributing to rules-archaeologist

Thanks for helping. The most useful contributions are **rule patterns it misses** in a language you know, **false finds** it should drop, **abbreviations** your legacy code uses, and **new languages**.

## Dev setup

```bash
git clone https://github.com/yashkkapilesh/rules-archaeologist && cd rules-archaeologist
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
rules-archaeologist demo
```

Runtime code must stay **standard library only** (Python 3.10+). `pytest` and `ruff` are dev-only.

## Run the checks

```bash
ruff check .
python -m pytest -q
```

If your change affects output, regenerate the committed examples (CI fails if they drift):

```bash
cd examples
rules-archaeologist dig legacy-bank --out-dir output -q
rules-archaeologist dig legacy-bank --llm-dry-run > output/llm-dry-run.json
```

`src/rules_archaeologist/demo/legacy-bank` is a copy of `examples/legacy-bank`; keep them in sync.

## Where things live

| Change | File |
|---|---|
| Abbreviations (`ACCT` to account), scope prefixes, technical names, domain words | `src/rules_archaeologist/humanize.py` (plain tables) |
| Operators and statements into English | `src/rules_archaeologist/conditions.py` |
| Detectors per language | `src/rules_archaeologist/detectors.py` (`DETECTORS` and `CATALOGUE`) |
| File extensions, comment syntax, unit names | `src/rules_archaeologist/langs.py` |
| Confidence, documentation check, strata | `src/rules_archaeologist/engine.py` |

## Add a detector

A detector is a function `def detect_x(src: Src) -> Iterator[Rule]`. Search `src.masked` (code with comments removed and string contents masked) and slice `src.text` for the real text; `src.rule(kind, offset, sentence, ...)` builds the `Rule` with file, line, unit and code excerpt. For conditions, reuse `conditional(src, start, cond, stmt, end)`, which parses, filters non-business comparisons and writes the sentence. Register it in `DETECTORS` for its languages, add a line to `CATALOGUE`, and add a test in `tests/test_engine.py` with a few made-up lines.

## Visual changes

Colours and fonts live in `src/rules_archaeologist/theme.py`; the dig drawing shared by the report and the card is `src/rules_archaeologist/dig.py`; SVG text is measured by `textfit.py` so nothing overflows. Check the report at 400px, 720px and 1280px wide in light and dark mode, and the card at 1200x630 and 600px wide. Refresh `docs/report.png` and `docs/dig.png` (Playwright, device scale factor 2). To record a terminal demo: `vhs docs/demo.tape`.
