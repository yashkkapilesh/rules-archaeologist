"""The dig: walk a codebase, read every supported file, run the detectors, then score,
group, check documentation, lay the files out as strata and number the finds.

Same files in, same catalogue out: there is no randomness and no model in here.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from rules_archaeologist import detectors as D
from rules_archaeologist import humanize as H
from rules_archaeologist.langs import AGE, detect, split_lines, units
from rules_archaeologist.models import (
    CONSTANT,
    CONSTRAINT,
    LEVEL_RANK,
    LOOKUP,
    RATE,
    STATUS,
    THRESHOLD,
    VALIDATION,
    Dig,
    Rule,
    SourceFile,
    Stratum,
)

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 5000
MAX_TOTAL_BYTES = 200 * 1024 * 1024
DOC_EXT = (".md", ".markdown", ".txt", ".rst", ".adoc")
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "target", "bin", "obj", "__pycache__",
             "venv", ".venv", "site-packages", "coverage"}
GRID_COLS = "ABCDEFGHIJKL"
BASE = {THRESHOLD: 0.62, STATUS: 0.62, "date": 0.62, RATE: 0.66, VALIDATION: 0.8, LOOKUP: 0.78,
        CONSTRAINT: 0.86, CONSTANT: 0.4}


class DigError(ValueError):
    pass


def _read(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:4096]:
        return None
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def walk(root: Path, exclude: list[str] | None = None
         ) -> tuple[list[tuple[str, Path]], list[Path], int, list[str]]:
    """Code files (rel, path), documentation files, skipped count and warnings."""
    exclude = exclude or []
    code: list[tuple[str, Path]] = []
    docs: list[Path] = []
    skipped = 0
    warnings: list[str] = []
    total = 0
    if root.is_file():
        return [(root.name, root)], [], 0, []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS
                             and not (Path(dirpath) / d).is_symlink())
        for name in sorted(filenames):
            p = Path(dirpath) / name
            rel = p.relative_to(root).as_posix()
            if name.startswith(".") or p.is_symlink() or any(x and x in rel for x in exclude):
                continue
            try:
                size = p.stat().st_size
            except OSError:
                continue
            if name.lower().endswith(DOC_EXT):
                if size <= MAX_FILE_BYTES:
                    docs.append(p)
                continue
            if detect(name, "") is None:
                continue
            if size > MAX_FILE_BYTES:
                skipped += 1
                warnings.append(f"skipped {rel}: larger than 2 MiB")
                continue
            total += size
            if len(code) >= MAX_FILES or total > MAX_TOTAL_BYTES:
                skipped += 1
                continue
            code.append((rel, p))
    if skipped and len(code) >= MAX_FILES:
        warnings.append(f"stopped at {MAX_FILES} files; narrow the path or use --exclude")
    return code, docs, skipped, warnings


def _stratum_of(rel: str) -> str:
    parent = rel.rsplit("/", 1)[0] if "/" in rel else "."
    return parent


def _score(r: Rule) -> float:
    s = BASE.get(r.kind, 0.5)
    if H.has_business_term(r.terms):
        s += 0.12
    if r.action and not r.action.startswith("the code takes"):
        s += 0.06
    if r.kind in (THRESHOLD, STATUS, "date") and not r.constants:
        s -= 0.12
    nums = [c for c in r.constants if re.fullmatch(r"-?\d+(\.\d+)?", c)]
    if nums and all(float(n) in (0, 1) for n in nums) and r.kind == THRESHOLD:
        s -= 0.1
    if r.kind in (CONSTANT, RATE) and "is fixed at" in r.sentence:
        s += 0.1
    if r.subject and H.is_technical(r.subject):
        s -= 0.25
    return round(max(0.05, min(0.97, s)), 2)


def _dedupe(rules: list[Rule]) -> list[Rule]:
    seen: set[tuple[str, int, str, str]] = set()
    out: list[Rule] = []
    for r in rules:
        key = (r.file, r.line, r.kind, r.sentence)
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    keep: list[Rule] = []
    for r in out:
        if r.kind == VALIDATION and not r.condition and any(
                o is not r and o.message == r.message and o.file == r.file for o in out):
            continue
        if r.kind in (CONSTANT, RATE):
            # an assignment that is the action of a condition belongs to that rule
            owner = next((o for o in out if o is not r and o.file == r.file and o.condition
                          and o.kind not in (CONSTANT, RATE) and 0 < r.line - o.line <= 3
                          and r.subject and r.subject.lower() in o.code.lower()), None)
            if owner:
                owner.constants = list(dict.fromkeys(owner.constants + r.constants))
                continue
        keep.append(r)
    return keep



def _norm(s: str) -> str:
    return "\n".join(re.sub(r"[^a-z0-9.,%]+", " ", ln.lower()) for ln in s.split("\n"))


def _documented(r: Rule, f: SourceFile, doc_text: str, doc_names: list[tuple[str, str]]) -> str:
    """Where the rule is written down: a nearby comment or a documentation file, else ''."""
    terms = {t for t in r.terms if len(t) >= 4 and t not in H.TECHNICAL}
    values = {H.clean_number(c).strip("'\"").lower() for c in r.constants if c}
    values = {v for v in values if v and v not in ("0", "1")}
    comments = f.comments
    for n in range(r.line - 3, r.line + 1):
        text = _norm(comments.get(n, ""))
        if not text:
            continue
        if any(re.search(rf"\b{re.escape(v)}\b", text) for v in values) or (
                len([t for t in terms if t in text]) >= 2):
            return f"comment at line {n}"
    if not doc_text or not values:
        return ""
    for name, text in doc_names:
        for line in text.split("\n"):
            if any(re.search(rf"(?<![\w.]){re.escape(_fmt_variants(v))}(?![\w])", line)
                   for v in values) and any(re.search(rf"\b{re.escape(t)}", line) for t in terms):
                return name
    return ""


def _fmt_variants(v: str) -> str:
    """'5000' is written '5,000' in docs; match the grouped form when it is long."""
    if re.fullmatch(r"\d{4,}", v) and not 1900 <= int(v) <= 2099:
        return f"{int(v):,}"
    return v


def dig(path: str | Path, exclude: list[str] | None = None, min_level: str = "low",
        site: str | None = None) -> Dig:
    root = Path(path)
    if not root.exists():
        raise DigError(f"no such file or folder: {path}")
    code, docs, skipped, warnings = walk(root, exclude)
    files: list[SourceFile] = []
    rules: list[Rule] = []
    for rel, p in code:
        text = _read(p)
        if text is None:
            skipped += 1
            continue
        lang = detect(rel, text)
        if not lang:
            continue
        lines = split_lines(text, lang)
        files.append(SourceFile(rel=rel, lang=lang, lines=lines, n_lines=len(lines),
                                stratum=_stratum_of(rel)))
    # Condition names (88 levels) usually live in copybooks: share them across COBOL files.
    cond_names: dict[str, tuple[str, list[str]]] = {}
    for f in files:
        if f.lang == "cobol":
            cond_names.update(D.cobol_88(f))
    for f in files:
        src = D.prepare(f, units(f.lines, f.lang), cond_names)
        rel = f.rel
        found: list[Rule] = []
        for det in D.DETECTORS.get(f.lang, ()):
            try:
                found.extend(det(src))
            except RecursionError:  # pragma: no cover - pathological input
                warnings.append(f"{rel}: a detector gave up on deeply nested code")
        rules.extend(_dedupe(sorted(found, key=lambda r: (r.line, r.kind))))
    doc_names: list[tuple[str, str]] = []
    for p in docs:
        t = _read(p)
        if t:
            rel = p.relative_to(root).as_posix() if root.is_dir() else p.name
            doc_names.append((rel, _norm(t)))
    doc_text = " ".join(t for _, t in doc_names)
    by_rel = {f.rel: f for f in files}
    for r in rules:
        r.confidence = _score(r)
        r.domain = H.domain_of(r.terms)
        if r.domain == "Other" and r.message:
            r.domain = H.domain_of(re.findall(r"[a-z]+", r.message.lower()))
        r.documented_by = _documented(r, by_rel[r.file], doc_text, doc_names)
        r.documented = bool(r.documented_by)
    rules = [r for r in rules if LEVEL_RANK[r.level] <= LEVEL_RANK[min_level]]
    strata = _strata(files, rules)
    name = site or (root.resolve().name if root.is_dir() else root.stem)
    return Dig(site=name, files=files, strata=strata, rules=_order(strata),
               docs=[n for n, _ in doc_names], skipped=skipped, warnings=warnings, min_level=min_level)


def _strata(files: list[SourceFile], rules: list[Rule]) -> list[Stratum]:
    groups: dict[str, list[SourceFile]] = {}
    for f in files:
        groups.setdefault(f.stratum, []).append(f)
    strata = []
    for name, fs in groups.items():
        by_lang: dict[str, int] = {}
        for f in fs:
            by_lang[f.lang] = by_lang.get(f.lang, 0) + f.n_lines
        langs = sorted(by_lang, key=lambda k: -by_lang[k])
        strata.append(Stratum(name=name, lang=langs[0], langs=langs, files=fs,
                              lines=sum(f.n_lines for f in fs)))
    # Newest languages near the surface, the oldest at the bottom of the dig.
    strata.sort(key=lambda s: (-AGE.get(s.lang, 2000), s.name))
    by_file: dict[str, list[Rule]] = {}
    for r in rules:
        by_file.setdefault(r.file, []).append(r)
    for i, s in enumerate(strata, 1):
        s.no = i
        off = 0
        for f in s.files:
            f.offset = off
            for r in sorted(by_file.get(f.rel, []), key=lambda r: (r.line, r.kind)):
                r.stratum, r.stratum_no = s.name, i
                r.x = (off + r.line - 0.5) / max(s.lines, 1)
                col = GRID_COLS[min(int(r.x * len(GRID_COLS)), len(GRID_COLS) - 1)]
                r.grid = f"{col}{i}"
                s.rules.append(r)
            off += f.n_lines
    return strata


def _order(strata: list[Stratum]) -> list[Rule]:
    out = []
    for s in strata:
        for r in s.rules:
            out.append(r)
            r.num = len(out)
            h = hashlib.sha1(f"{r.file}|{r.line}|{r.kind}|{r.sentence}".encode()).hexdigest()
            r.rid = f"R{h[:6]}"
    return out
