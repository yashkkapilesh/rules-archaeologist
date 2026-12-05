"""Deterministic rule extraction.

Each detector scans one file's code (comments removed, string literals masked while
searching) and yields ``Rule`` objects: conditionals with business constants (IF / WHEN /
CASE / EVALUATE / switch), validation messages, lookup tables, check constraints, COBOL
level-88 status codes, rates and fixed values. The engine then scores confidence, assigns
domains and checks documentation. Detectors are plain functions listed in ``DETECTORS`` so
new ones are easy to add (see CONTRIBUTING.md).
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from rules_archaeologist import conditions as C
from rules_archaeologist import humanize as H
from rules_archaeologist.langs import C_LIKE, mask_strings
from rules_archaeologist.models import (
    CONSTANT,
    CONSTRAINT,
    DATE,
    LOOKUP,
    RATE,
    STATUS,
    THRESHOLD,
    VALIDATION,
    Rule,
    SourceFile,
)

MAX_ENTRIES_SHOWN = 4
_COBOL_VERBS = (r"THEN|MOVE|COMPUTE|PERFORM|DISPLAY|ADD|SUBTRACT|MULTIPLY|DIVIDE|SET|GO|CONTINUE|"
                r"NEXT|IF|EVALUATE|INITIALIZE|STRING|CALL|WRITE|READ|EXIT|STOP|ELSE|END-IF|"
                r"REWRITE|ACCEPT|INSPECT|UNSTRING|GOBACK|WHEN|END-EVALUATE")
_COBOL_COND_END = re.compile(rf"(?<![\w-])(?:{_COBOL_VERBS})(?![\w-])|\.(?=\s|$)", re.I)
_COBOL_BRANCH_END = re.compile(r"(?<![\w-])(?:ELSE|END-IF|IF|EVALUATE|WHEN|END-EVALUATE)(?![\w-])"
                               r"|\.(?=\s|$)", re.I)
_COBOL_STMT = re.compile(r"(?<![\w-])(?:MOVE|COMPUTE|PERFORM|DISPLAY|ADD|SUBTRACT|MULTIPLY|DIVIDE|"
                         r"SET|GO|CALL|CONTINUE|INITIALIZE)(?![\w-])", re.I)


@dataclass
class Src:
    """One file prepared for scanning: original and masked streams with a line index."""

    file: SourceFile
    text: str
    masked: str
    starts: list[int]
    cond_names: dict[str, tuple[str, list[str]]]
    units: dict[int, str]

    def line_of(self, offset: int) -> int:
        idx = bisect.bisect_right(self.starts, offset) - 1
        return self.file.lines[max(idx, 0)].no

    def code_at(self, line: int) -> str:
        return self.file.lines[line - 1].code.strip() if 0 < line <= len(self.file.lines) else ""

    def excerpt(self, start: int, end: int) -> str:
        a, b = self.line_of(start), self.line_of(max(start, end - 1))
        rows = [self.code_at(n) for n in range(a, min(b, a + 3) + 1)]
        return " ".join(r for r in rows if r)[:400]

    def rule(self, kind: str, offset: int, sentence: str, end: int | None = None, **kw: object) -> Rule:
        line = self.line_of(offset)
        return Rule(kind=kind, file=self.file.rel, line=line, lang=self.file.lang,
                    sentence=_cap(sentence), code=self.excerpt(offset, end or offset + 1),
                    unit=self.units.get(line, ""), **kw)  # type: ignore[arg-type]


_KNOWN = re.compile(
    r"(?im)^\s*(?:(?:public|private|protected|internal|static|final|readonly|const|export)\s+)*"
    r"(?:[\w<>]+\s+)?([A-Za-z_][\w$]*)(?:\s+CONSTANT\s+[\w(),\s]+?)?\s*(?::=|=)\s*([-+]?\d+(?:\.\d+)?)"
    r"[dDfFmMlL]?\s*;?\s*$")


def known_constants(f: SourceFile) -> dict[str, str]:
    """Names bound to a single number in this file: ``c_min_score CONSTANT NUMBER := 580``."""
    out: dict[str, str] = {}
    for ln in f.lines:
        m = _COBOL_VALUE.match(ln.code) if f.lang == "cobol" else _KNOWN.match(ln.code)
        if m and float(m.group(2)) != 0:
            out[m.group(1).lower()] = H.clean_number(m.group(2))
    return out


def prepare(f: SourceFile, unit_map: dict[int, str],
            cond_names: dict[str, tuple[str, list[str]]] | None = None) -> Src:
    starts: list[int] = []
    pos = 0
    texts, masks = [], []
    for ln in f.lines:
        starts.append(pos)
        texts.append(ln.code)
        masks.append(mask_strings(ln.code))
        pos += len(ln.code) + 1
    text = "\n".join(texts)
    masked = "\n".join(masks)
    C.KNOWN.clear()
    C.KNOWN.update(known_constants(f))
    names = cond_names if cond_names is not None else (cobol_88(f) if f.lang == "cobol" else {})
    return Src(f, text, masked, starts, names if f.lang == "cobol" else {}, unit_map)


def _cap(s: str) -> str:
    s = " ".join(s.split())
    s = s[:1].upper() + s[1:] if s else s
    return s if s.endswith((".", "”.")) else s + "."


# ---- shared: turn a condition and its action into a rule --------------------------------

def _keep(parts: list[tuple[str, C.Comparison]], act: C.Action, src: Src) -> bool:
    if act.reject:
        return True
    for _, cmp in parts:
        if cmp.cond_name:
            if cmp.cond_name.upper() in src.cond_names:
                return True
            continue
        if H.is_technical(cmp.subject):
            continue
        lits = cmp.literal_values
        if lits:
            if any(v.strip("'\"").lower() not in H.NULLS for v in lits):
                return True
            continue
        if cmp.values and not any(v.lower() in H.NULLS for v in cmp.values):
            subj = H.words(cmp.subject)
            other = H.words(cmp.values[0])
            if H.has_business_term(subj) and H.has_business_term(other):
                return True
    return False


def _kind(parts: list[tuple[str, C.Comparison]], act: C.Action) -> str:
    if act.reject:
        return VALIDATION
    kinds = []
    for _, cmp in parts:
        if cmp.cond_name:
            kinds.append(STATUS)
            continue
        lits = cmp.literal_values
        subj = set(H.words(cmp.subject))
        if any(v[:1] in "'\"`" for v in lits):
            kinds.append(DATE if any(re.match(r"'\d{4}-\d{2}-\d{2}'", v) for v in lits) else STATUS)
        elif any(re.match(r"(?:DATE|TO_DATE)", v, re.I) for v in lits) or subj & H.DATE_WORDS \
                or re.search(r"months_between|sysdate|add_months|days", cmp.subject, re.I):
            kinds.append(DATE)
        else:
            kinds.append(THRESHOLD)
    for k in (THRESHOLD, DATE, STATUS):
        if k in kinds:
            return k
    return THRESHOLD


def _constants(parts: list[tuple[str, C.Comparison]], act: C.Action, src: Src) -> list[str]:
    out: list[str] = []
    for _, cmp in parts:
        if cmp.cond_name and cmp.cond_name.upper() in src.cond_names:
            out.extend(src.cond_names[cmp.cond_name.upper()][1])
        out.extend(v for v in cmp.literal_values)
    if act.value and H.is_literal(act.value):
        out.append(act.value)
    for _, cmp in parts:  # named constants resolved to their value
        out.extend(C.KNOWN[v.strip().lower()] for v in cmp.values if v.strip().lower() in C.KNOWN)
    return [H.clean_number(v) if not v.startswith(("'", '"')) else v for v in dict.fromkeys(out)]


def conditional(src: Src, start: int, cond: str, stmt: str, end: int, label: str = "When") -> Rule | None:
    parts = C.parse(cond, src.file.lang)
    if not parts:
        return None
    act = C.action(stmt, src.file.lang, src.cond_names)
    if not _keep(parts, act, src):
        return None
    words = C.sentence(parts, src.cond_names)
    then = act.text or "the code takes a separate branch"
    subject = next((c.subject for _, c in parts if c.subject), "")
    terms = [w for _, c in parts for w in H.words(c.cond_name or c.subject)]
    terms += H.words(act.target) if act.target else []
    return src.rule(_kind(parts, act), start, f"{label} {words}, {then}", end,
                    subject=subject, condition=" ".join(cond.split()), action=act.text,
                    constants=_constants(parts, act, src), message=act.message, terms=terms)


# ---- COBOL ---------------------------------------------------------------------------------

_88 = re.compile(r"^\s*88\s+([\w-]+)\s+VALUES?\s+(?:ARE\s+|IS\s+)?(.+?)\.?\s*$", re.I)
_LEVEL = re.compile(r"^\s*(0[1-9]|[1-4]\d|77)\s+([\w-]+)", re.I)


def cobol_88(f: SourceFile) -> dict[str, tuple[str, list[str]]]:
    out: dict[str, tuple[str, list[str]]] = {}
    parent = ""
    for ln in f.lines:
        m = _LEVEL.match(ln.code)
        if m and m.group(2).upper() != "FILLER":
            parent = m.group(2).upper()
            continue
        m = _88.match(ln.code)
        if m and parent:
            vals = re.findall(r"'(?:[^']|'')*'|\"[^\"]*\"|[-+]?\d+(?:\.\d+)?", m.group(2))
            if vals:
                out[m.group(1).upper()] = (parent, vals)
    return out


def detect_cobol_88(src: Src) -> Iterator[Rule]:
    parent = ""
    for ln in src.file.lines:
        m = _LEVEL.match(ln.code)
        if m:
            parent = m.group(2).upper()
            continue
        m = _88.match(ln.code)
        if not (m and parent) or m.group(1).upper() not in src.cond_names:
            continue
        _, vals = src.cond_names[m.group(1).upper()]
        meaning = C._meaning(m.group(1), parent)
        shown = " or ".join(H.literal(v) for v in vals)
        offset = src.starts[ln.no - 1]
        yield src.rule(STATUS, offset, f"{H.phrase(parent)} {shown} means {meaning}",
                       subject=parent, condition=ln.code.strip(), constants=vals,
                       terms=H.words(parent) + H.words(m.group(1)))


def _cobol_branch(src: Src, pos: int) -> tuple[str, int]:
    """The first statement after ``pos`` up to the end of the branch."""
    m = re.match(r"\s*THEN\b", src.masked[pos:], re.I)
    if m:
        pos += m.end()
    end_m = _COBOL_BRANCH_END.search(src.masked, pos)
    end = end_m.start() if end_m else len(src.text)
    body = src.text[pos:end]
    stmts = [m.start() for m in _COBOL_STMT.finditer(mask_strings(body))]
    if len(stmts) > 1:
        body = body[: stmts[1]]
    return body, end


def detect_cobol_if(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"(?<![\w-])IF(?![\w-])", src.masked, re.I):
        cs = m.end()
        e = _COBOL_COND_END.search(src.masked, cs)
        ce = e.start() if e else len(src.text)
        stmt, end = _cobol_branch(src, ce)
        r = conditional(src, m.start(), src.text[cs:ce], stmt, end)
        if r:
            yield r


def detect_cobol_evaluate(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"(?<![\w-])EVALUATE\s+([\w-]+(?:\s+OF\s+[\w-]+)?)", src.masked, re.I):
        subject = src.text[m.start(1):m.end(1)].split()[0]
        end_m = re.search(r"(?<![\w-])END-EVALUATE(?![\w-])|\.(?=\s|$)", src.masked[m.end():], re.I)
        end = m.end() + (end_m.start() if end_m else len(src.masked) - m.end())
        block_m = src.masked[m.end():end]
        whens = [w for w in re.finditer(r"(?<![\w-])WHEN(?![\w-])", block_m, re.I)]
        if subject.upper() == "TRUE":
            for w in whens:
                ws = m.end() + w.end()
                e = _COBOL_COND_END.search(src.masked, ws)
                ce = e.start() if e and e.start() < end else end
                stmt, bend = _cobol_branch(src, ce)
                r = conditional(src, m.end() + w.start(), src.text[ws:ce], stmt, min(bend, end))
                if r:
                    yield r
            continue
        entries: list[tuple[str, str]] = []
        target = ""
        for i, w in enumerate(whens):
            ws = m.end() + w.end()
            we = m.end() + whens[i + 1].start() if i + 1 < len(whens) else end
            seg = src.text[ws:we]
            sm = _COBOL_STMT.search(mask_strings(seg))
            key = (seg[: sm.start()] if sm else seg).strip()
            stmt = seg[sm.start():] if sm else ""
            act = C.action(stmt, "cobol", src.cond_names)
            if act.target and not target:
                target = act.target
            entries.append((key, act.value or act.text))
        yield from _lookup(src, m.start(), subject, target, entries, end)


def _lookup(src: Src, start: int, subject: str, target: str, entries: list[tuple[str, str]],
            end: int) -> Iterator[Rule]:
    lits = [(k, v) for k, v in entries if k and (H.is_literal(k.split()[0]) or k.upper() == "OTHER"
                                                 or k.lower() == "default")]
    if len([k for k, _ in lits if k.upper() not in ("OTHER", "DEFAULT")]) < 2:
        return
    rows = []
    for k, v in lits:
        key = "anything else" if k.upper() in ("OTHER", "DEFAULT", "ELSE") else ", ".join(
            H.literal(x) for x in re.findall(r"'(?:[^']|'')*'|\"[^\"]*\"|[-\w.]+", k)
            if x.upper() not in ("THRU", "THROUGH", "OR", "ALSO"))
        val = H.literal(v) if H.is_literal(v) else (H.expression(v) if v else "no change")
        rows.append((key, val))
    shown = "; ".join(f"{k} → {v}" for k, v in rows[:MAX_ENTRIES_SHOWN])
    more = len(rows) - MAX_ENTRIES_SHOWN
    tail = f"; and {more} more" if more > 0 else ""
    subj = H.expression(subject) if re.search(r"[*/+()-]\s", subject + " ") else H.phrase(subject)
    if target and H.words(target) == H.words(subject):
        what = "is translated"
    else:
        what = f"sets {H.phrase(target)}" if target else "chooses the outcome"
    consts = [k for k, _ in lits if k.upper() not in ("OTHER", "DEFAULT")]
    consts += [v for _, v in lits if v and H.is_literal(v)]
    yield src.rule(LOOKUP, start, f"{subj} {what} by a table: {shown}{tail}", end,
                   subject=subject, entries=rows, constants=consts[:12],
                   terms=H.words(subject) + H.words(target))


_COBOL_MSG = re.compile(r"MOVE\s+'((?:[^']|'')+)'\s+TO\s+([\w-]*(?:MSG|MESSAGE|ERR|ERROR|REASON)[\w-]*)"
                        r"|DISPLAY\s+'((?:[^']|'')*(?:ERROR|INVALID|REJECT|EXCEED|NOT ALLOWED|MUST|"
                        r"DENIED|FAIL)(?:[^']|'')*)'", re.I)


def detect_cobol_compute(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"(?<![\w-])COMPUTE\s+([\w-]+)(?:\s+ROUNDED)?\s*=\s*", src.masked, re.I):
        e = _COBOL_COND_END.search(src.masked, m.end())
        expr = src.text[m.end(): e.start() if e else len(src.text)]
        yield from _fixed(src, m.start(), m.group(1), expr, compute=True)


_COBOL_VALUE = re.compile(r"^\s*(?:0[1-9]|[1-4]\d|77)\s+([\w-]+)\s+PIC(?:TURE)?\s+\S+\s+VALUE\s+"
                          r"(?:IS\s+)?([-+]?\d*\.?\d+)\s*\.?\s*$", re.I)


def detect_cobol_value(src: Src) -> Iterator[Rule]:
    for ln in src.file.lines:
        m = _COBOL_VALUE.match(ln.code)
        if m:
            yield from _fixed(src, src.starts[ln.no - 1], m.group(1), m.group(2), declared=True)


# ---- fixed values and rates (all languages) -------------------------------------------------

_NUM = re.compile(r"(?<![\w.$#-])(\d+\.\d+|\d{2,})(?![\w.])")


def _fixed(src: Src, start: int, target: str, expr: str, compute: bool = False,
           declared: bool = False) -> Iterator[Rule]:
    nums = [n for n in _NUM.findall(mask_strings(expr)) if float(n) not in (0, 1, 100)]
    if not nums or H.is_technical(target):
        return
    tw = H.words(target)
    if not H.has_business_term(tw) and not set(tw) & H.RATE_WORDS:
        return
    decimals = [n for n in nums if "." in n]
    is_rate = bool(set(tw) & H.RATE_WORDS) or any(0 < float(n) < 1 for n in decimals)
    lit = nums[0]
    pct = H.percent(lit)
    if declared or H.clean_number(expr.strip()) == lit:
        val = H.number(lit) + (f" ({pct})" if pct and is_rate else "")
        sentence = f"{H.phrase(target)} is fixed at {val}"
    else:
        sentence = f"{'calculate ' if compute else 'set '}{H.phrase(target)} as {H.expression(expr)}"
    yield src.rule(RATE if is_rate else CONSTANT, start, sentence, subject=target,
                   condition="", action=sentence, constants=nums, terms=tw)


_ASSIGN = re.compile(r"(?m)(?:^|;|\{)\s*(?:(?:public|private|protected|internal|static|final|readonly|const|"
                     r"let|var|decimal|double|float|int|long|BigDecimal|number)\s+)*([A-Za-z_][\w.$]*)"
                     r"(?:\s+CONSTANT\s+[\w(),\s]+?)?(?:\s+[\w(),]+)?\s*(?::=|=)(?!=)\s*([^;\n]+)")


def detect_assignments(src: Src) -> Iterator[Rule]:
    for m in _ASSIGN.finditer(src.masked):
        target = m.group(1)
        if target.lower() in ("if", "elif", "while", "return", "for"):
            continue
        expr = src.text[m.start(2):m.end(2)].rstrip(";, ")
        if (not _NUM.search(mask_strings(expr)) or re.search(r"\bnew\b|\(\s*\)", expr)
                or expr.lstrip().startswith(("{", "[", "Map."))):
            continue
        declared = bool(re.match(r"[-+]?\d*\.?\d+[dDfFmMlL]?$", expr.strip()))
        yield from _fixed(src, m.start(1), target, expr, declared=declared)


# ---- PL/SQL and SQL ------------------------------------------------------------------------

def _plsql_stmt(src: Src, pos: int) -> tuple[str, int]:
    depth = 0
    i = pos
    while i < len(src.masked):
        ch = src.masked[i]
        depth += ch == "("
        depth -= ch == ")"
        if ch == ";" and depth <= 0:
            break
        if depth <= 0 and re.match(r"\s(ELSIF|ELSE|END|WHEN)\b", src.masked[i:i + 7], re.I):
            break
        i += 1
    return src.text[pos:i], i


def detect_plsql_if(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\b(IF|ELSIF)\b", src.masked, re.I):
        before = src.masked[max(0, m.start() - 6):m.start()]
        if re.search(r"END\s*$", before, re.I):
            continue
        t = re.search(r"\bTHEN\b", src.masked[m.end():], re.I)
        if not t:
            continue
        cs, ce = m.end(), m.end() + t.start()
        stmt, end = _plsql_stmt(src, m.end() + t.end())
        r = conditional(src, m.start(), src.text[cs:ce], stmt, end)
        if r:
            yield r


def detect_plsql_case(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\bCASE\b", src.masked, re.I):
        if re.search(r"END\s*$", src.masked[max(0, m.start() - 6):m.start()], re.I):
            continue
        end_m = re.search(r"\bEND(\s+CASE)?\b", src.masked[m.end():], re.I)
        end = m.end() + (end_m.start() if end_m else len(src.masked) - m.end())
        block = src.masked[m.end():end]
        first = re.search(r"\bWHEN\b", block, re.I)
        if not first:
            continue
        subject = src.text[m.end(): m.end() + first.start()].strip()
        whens = list(re.finditer(r"\b(WHEN|ELSE)\b", block, re.I))
        entries: list[tuple[str, str]] = []
        target = ""
        for i, w in enumerate(whens):
            ws = m.end() + w.end()
            we = m.end() + whens[i + 1].start() if i + 1 < len(whens) else end
            seg = src.text[ws:we]
            if w.group(1).upper() == "ELSE":
                key, val = "OTHER", seg
            else:
                parts = re.split(r"\bTHEN\b", seg, maxsplit=1, flags=re.I)
                if len(parts) < 2:
                    continue
                key, val = parts
            act = C.action(val, src.file.lang)
            if not subject and key != "OTHER":
                r = conditional(src, m.end() + w.start(), key, val, we)
                if r:
                    yield r
                continue
            if act.target and not target:
                target = act.target
            v = act.value or val.strip().rstrip(";").strip()
            entries.append((key.strip(), v))
        if subject:
            yield from _lookup(src, m.start(), subject, target or _case_target(src, m.start()), entries, end)


def _case_target(src: Src, pos: int) -> str:
    """``v_weight := CASE ...``: the variable the CASE expression is assigned to."""
    m = re.search(r"([\w.$]+)\s*(?::=|=)\s*$", src.masked[max(0, pos - 80):pos])
    return m.group(1) if m else ""


def detect_decode(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\bDECODE\s*\(", src.masked, re.I):
        depth, i = 1, m.end()
        while i < len(src.masked) and depth:
            depth += src.masked[i] == "("
            depth -= src.masked[i] == ")"
            i += 1
        args = [a.strip() for a in re.findall(r"'(?:[^']|'')*'|[^,]+", src.text[m.end(): i - 1])]
        if len(args) < 5:
            continue
        subject, rest = args[0], args[1:]
        entries = [(rest[j], rest[j + 1]) for j in range(0, len(rest) - 1, 2)]
        if len(rest) % 2:
            entries.append(("OTHER", rest[-1]))
        yield from _lookup(src, m.start(), subject, _case_target(src, m.start()), entries, i)


def detect_check(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\bCHECK\s*\(", src.masked, re.I):
        depth, i = 1, m.end()
        while i < len(src.masked) and depth:
            depth += src.masked[i] == "("
            depth -= src.masked[i] == ")"
            i += 1
        cond = src.text[m.end(): i - 1]
        parts = C.parse(cond, src.file.lang)
        if not parts:
            continue
        table = src.units.get(src.line_of(m.start()), "")
        where = f" in {H.phrase(table)}" if table else ""
        words = C.sentence(parts, src.cond_names)
        subject = parts[0][1].subject
        yield src.rule(CONSTRAINT, m.start(), f"{words} (the database rejects any other value{where})", i,
                       subject=subject, condition=" ".join(cond.split()),
                       constants=_constants(parts, C.Action(), src),
                       terms=[w for _, c in parts for w in H.words(c.subject)] + H.words(table))


_RAISE = re.compile(r"raise_application_error\s*\(\s*-?\d+\s*,\s*'(?:[^']|'')*'"
                    r"|throw\s+new\s+[\w.]+\s*\(\s*[\"'`](?:[^\"'`\\]|\\.)*[\"'`]"
                    r"|raise\s+\w+\s*\(\s*f?[\"'](?:[^\"'\\]|\\.)*[\"']", re.I)


def detect_messages(src: Src) -> Iterator[Rule]:
    """Validation messages not already explained by an enclosing condition."""
    pattern = _COBOL_MSG if src.file.lang == "cobol" else _RAISE
    for m in pattern.finditer(src.text):
        act = C.action(m.group(0), src.file.lang)
        if not act.message:
            continue
        unit = src.units.get(src.line_of(m.start()), "")
        where = f" in {H.phrase(unit)}" if unit else ""
        yield src.rule(VALIDATION, m.start(), f"{where.strip().capitalize() or 'The code'} can "
                       f"reject with “{act.message}”", m.end(),
                       message=act.message, action=act.text,
                       terms=[w.lower() for w in re.findall(r"[A-Za-z][a-z]{2,}", act.message)])


# ---- C-like and Python ---------------------------------------------------------------------

def _balanced(s: str, pos: int, open_ch: str = "(", close_ch: str = ")") -> int:
    depth = 0
    for i in range(pos, len(s)):
        depth += s[i] == open_ch
        depth -= s[i] == close_ch
        if depth == 0:
            return i
    return len(s) - 1


def _c_stmt(src: Src, pos: int) -> tuple[str, int]:
    m = re.match(r"\s*\{?\s*", src.masked[pos:])
    p = pos + (m.end() if m else 0)
    e = src.masked.find(";", p)
    nb = src.masked.find("}", p)
    if e < 0 or (0 <= nb < e):
        e = nb if nb >= 0 else len(src.masked)
    return src.text[p:e], e


def detect_c_if(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\bif\s*\(", src.masked):
        open_at = m.end() - 1
        close = _balanced(src.masked, open_at)
        stmt, end = _c_stmt(src, close + 1)
        r = conditional(src, m.start(), src.text[open_at + 1:close], stmt, end)
        if r:
            yield r


def detect_switch(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"\bswitch\s*\(", src.masked):
        close = _balanced(src.masked, m.end() - 1)
        subject = src.text[m.end():close].strip()
        brace = src.masked.find("{", close)
        if brace < 0:
            continue
        end = _balanced(src.masked, brace, "{", "}")
        block = src.masked[brace + 1:end]
        cases = list(re.finditer(r"\b(?:case\s+(.+?)|default)\s*(?::|->)", block))
        entries: list[tuple[str, str]] = []
        target = ""
        for i, c in enumerate(cases):
            s0 = brace + 1 + c.end()
            s1 = brace + 1 + cases[i + 1].start() if i + 1 < len(cases) else end
            seg = src.text[s0:s1]
            stmt = seg.split(";")[0]
            key = src.text[brace + 1 + c.start(1): brace + 1 + c.end(1)] if c.group(1) else "default"
            if not stmt.strip() and i + 1 < len(cases):  # fall-through: shares the next body
                stmt = src.text[brace + 1 + cases[i + 1].end(): s1].split(";")[0]
            act = C.action(stmt, src.file.lang)
            if act.target and not target:
                target = act.target
            entries.append((key, act.value or act.text))
        yield from _lookup(src, m.start(), subject, target, entries, end)


_MAP = re.compile(r"([A-Za-z_][\w.]*)\s*(?::\s*[\w\[\], ]+)?\s*=\s*(?:Map\.of\s*\(|\{)")


def detect_maps(src: Src) -> Iterator[Rule]:
    for m in _MAP.finditer(src.masked):
        is_call = m.group(0).rstrip().endswith("(")
        open_at = m.end() - 1
        close = _balanced(src.masked, open_at, "(" if is_call else "{", ")" if is_call else "}")
        body = src.text[m.end():close]
        if is_call:
            items = [a.strip() for a in re.findall(r"\"[^\"]*\"|'[^']*'|[^,]+", body)]
            pairs = [(items[i], items[i + 1]) for i in range(0, len(items) - 1, 2)]
        else:
            pairs = re.findall(r"(['\"][^'\"]+['\"])\s*:\s*(['\"][^'\"]*['\"]|-?\d+(?:\.\d+)?)", body)
        pairs = [(k, v) for k, v in pairs if H.is_literal(k) and H.is_literal(v)]
        if len(pairs) >= 3 and not H.is_technical(m.group(1)):
            name = m.group(1)
            if not H.has_business_term(H.words(name)):
                continue
            rows = [(H.literal(k), H.literal(v)) for k, v in pairs]
            shown = "; ".join(f"{k} → {v}" for k, v in rows[:MAX_ENTRIES_SHOWN])
            more = len(rows) - MAX_ENTRIES_SHOWN
            tail = f"; and {more} more" if more > 0 else ""
            yield src.rule(LOOKUP, m.start(), f"{H.phrase(name)} maps {shown}{tail}",
                           close, subject=name, entries=rows,
                           constants=[k for k, _ in pairs][:12], terms=H.words(name))


def detect_py_if(src: Src) -> Iterator[Rule]:
    for m in re.finditer(r"(?m)^[ \t]*(if|elif)\b", src.masked):
        i, depth = m.end(), 0
        while i < len(src.masked):
            ch = src.masked[i]
            depth += ch in "([{"
            depth -= ch in ")]}"
            if ch == ":" and depth == 0:
                break
            i += 1
        cond = src.text[m.end():i]
        rest = src.text[i + 1:].lstrip(" \t")
        if rest.startswith("\n"):
            rest = rest.lstrip()
        stmt = rest.split("\n", 1)[0]
        r = conditional(src, m.start(1), cond, stmt, i + 1 + len(stmt))
        if r:
            yield r


Detector = Callable[[Src], Iterator[Rule]]
DETECTORS: dict[str, tuple[Detector, ...]] = {
    "cobol": (detect_cobol_88, detect_cobol_if, detect_cobol_evaluate, detect_cobol_compute,
              detect_cobol_value, detect_messages),
    "plsql": (detect_plsql_if, detect_plsql_case, detect_decode, detect_check, detect_assignments,
              detect_messages),
    "sql": (detect_check, detect_plsql_case, detect_decode),
    "python": (detect_py_if, detect_maps, detect_assignments, detect_messages),
}
for _lang in C_LIKE:
    DETECTORS[_lang] = (detect_c_if, detect_switch, detect_maps, detect_assignments, detect_messages)

# The catalogue of detectors, used by ``rules-archaeologist detectors`` and the report rubric.
CATALOGUE = (
    ("conditional", "IF / ELSIF / WHEN / if / elif",
     "A condition comparing a business field to a constant, a status code, a date or another "
     "business field, with the action it triggers."),
    ("evaluate-case", "EVALUATE / CASE / switch / DECODE",
     "Two or more literal branches that pick a value: written up as a lookup table."),
    ("level-88", "COBOL 88-level condition names",
     "A named status code (88 ACCT-DORMANT VALUE 'D') read as a definition."),
    ("check-constraint", "SQL CHECK (...)", "A database constraint on a column's allowed values."),
    ("validation", "raise_application_error, throw, raise, error MOVE/DISPLAY",
     "A message the system rejects input with; merged into its condition when there is one."),
    ("lookup-map", "dict / object / Map.of literals",
     "Three or more literal key-value pairs held in a business-named table."),
    ("rate-fixed", "COMPUTE, :=, =, VALUE, CONSTANT",
     "A rate (a decimal below 1 or a rate-like name) or another fixed number in business arithmetic."),
)
