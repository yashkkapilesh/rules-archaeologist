"""Parse a condition or a statement, in any of the supported languages, into plain English."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from rules_archaeologist import humanize as H

_COBOL_OPS = (
    (r"\bIS\s+NOT\s+GREATER\s+THAN\s+OR\s+EQUAL\s+TO\b", "<"),
    (r"\bIS\s+NOT\s+LESS\s+THAN\s+OR\s+EQUAL\s+TO\b", ">"),
    (r"\b(?:IS\s+)?GREATER\s+THAN\s+OR\s+EQUAL\s+TO\b", ">="),
    (r"\b(?:IS\s+)?LESS\s+THAN\s+OR\s+EQUAL\s+TO\b", "<="),
    (r"\b(?:IS\s+)?NOT\s+GREATER\s+THAN\b", "<="),
    (r"\b(?:IS\s+)?NOT\s+LESS\s+THAN\b", ">="),
    (r"\b(?:IS\s+)?GREATER\s+THAN\b", ">"),
    (r"\b(?:IS\s+)?LESS\s+THAN\b", "<"),
    (r"\b(?:IS\s+)?NOT\s+EQUALS?(?:\s+TO)?\b", "!="),
    (r"\b(?:IS\s+)?EQUALS?(?:\s+TO)?\b", "="),
    (r"\bIS\s+NOT\s*=", "!="),
    (r"\bNOT\s*=", "!="),
    (r"\bIS\s*(?=[<>=])", ""),
)
_JOIN = re.compile(r"\s+(AND|OR)\s+|\s*(&&|\|\|)\s*", re.I)
_CMP = re.compile(r"^(.+?)\s*(>=|<=|<>|!==|===|!=|==|\^=|=>|>|<|=)\s*(.+)$")
_IN = re.compile(r"^(.+?)\s+(NOT\s+)?IN\s*\((.+)\)$", re.I | re.S)
_BETWEEN = re.compile(r"^(.+?)\s+(NOT\s+)?BETWEEN\s+(.+?)\s+~~\s+(.+)$", re.I)
_EQUALS = re.compile(r"^(!?)\s*([\w.$]+(?:\(\))?)\.(?:equals|equalsIgnoreCase|Equals)\s*\(\s*(.+?)\s*\)$")
_INCLUDES = re.compile(r"^\[(.+)\]\.includes\(\s*([\w.$]+)\s*\)$")
_PY_IN = re.compile(r"^(.+?)\s+(not\s+in|in)\s+[(\[{](.+)[)\]}]$")
_IDENT = re.compile(r"^!?\s*(?:NOT\s+)?[A-Za-z_:][\w$#.:-]*(?:\(\))?$", re.I)


@dataclass
class Comparison:
    subject: str
    op: str
    values: list[str] = field(default_factory=list)
    negated: bool = False
    cond_name: str = ""  # COBOL 88-level name or boolean identifier

    @property
    def literal_values(self) -> list[str]:
        return [v for v in self.values if H.is_literal(v)]


def _depth_split(text: str) -> list[tuple[str, str]]:
    """Split on AND/OR at paren depth 0. Returns (joiner, part) pairs; first joiner is ''."""
    out: list[tuple[str, str]] = []
    depth = 0
    last = 0
    joiner = ""
    i = 0
    masked = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: "_" * len(m.group(0)), text)
    while i < len(text):
        ch = masked[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0:
            m = _JOIN.match(masked, i)
            if m and (m.group(1) or m.group(2)):
                out.append((joiner, text[last:i]))
                tok = (m.group(1) or m.group(2)).lower()
                joiner = "and" if tok in ("and", "&&") else "or"
                i = m.end()
                last = i
                continue
        i += 1
    out.append((joiner, text[last:]))
    return [(j, p.strip()) for j, p in out if p.strip()]


def _strip_parens(s: str) -> str:
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0 and i < len(s) - 1:
                ok = False
                break
        if not ok:
            break
        s = s[1:-1].strip()
    return s


def normalise(cond: str, lang: str) -> str:
    c = " ".join(cond.split())
    if lang == "cobol":
        for pat, rep in _COBOL_OPS:
            c = re.sub(pat, f" {rep} " if rep else "", c, flags=re.I)
    c = re.sub(r"\bBETWEEN\s+(\S+)\s+AND\s+(\S+)", r"BETWEEN \1 ~~ \2", c, flags=re.I)
    c = re.sub(r"\bis\s+not\b(?=\s+['\"\d])", "!=", c) if lang == "python" else c
    return " ".join(c.split())


def _values(text: str) -> list[str]:
    parts = re.findall(r"'(?:[^']|'')*'|\"[^\"]*\"|[^,\s]+", text)
    return [p.strip() for p in parts if p.strip()]


def parse(cond: str, lang: str) -> list[tuple[str, Comparison]]:
    """Parse a condition into (joiner, Comparison) pairs."""
    out: list[tuple[str, Comparison]] = []
    for joiner, raw in _depth_split(normalise(cond, lang)):
        part = _strip_parens(raw)
        neg = False
        m = re.match(r"^(?:NOT\s+|!\s*(?!=))(.*)$", part, re.I)
        if m:
            neg = True
            part = _strip_parens(m.group(1))
        cmp = _one(part, lang)
        if cmp is None:
            continue
        cmp.negated = cmp.negated != neg
        out.append((joiner, cmp))
    return out


def _one(part: str, lang: str) -> Comparison | None:
    m = _BETWEEN.match(part)
    if m:
        return Comparison(m.group(1).strip(), "between", [m.group(3), m.group(4)], bool(m.group(2)))
    m = _IN.match(part)
    if m:
        return Comparison(m.group(1).strip(), "in", _values(m.group(3)), bool(m.group(2)))
    m = _PY_IN.match(part)
    if m and lang in ("python", "javascript"):
        return Comparison(m.group(1).strip(), "in", _values(m.group(3)), m.group(2) != "in")
    m = _EQUALS.match(part)
    if m:
        a, b = m.group(2), m.group(3)
        if H.is_literal(a) and not H.is_literal(b):
            a, b = b, a
        return Comparison(a, "=", [b], bool(m.group(1)))
    m = _INCLUDES.match(part)
    if m:
        return Comparison(m.group(2), "in", _values(m.group(1)))
    m = _CMP.match(part)
    if m and m.group(2) != "=>":
        lhs, op, rhs = m.group(1).strip(), m.group(2), m.group(3).strip()
        if H.is_literal(lhs) and not H.is_literal(rhs):
            lhs, rhs, op = rhs, lhs, H.INVERT[op]
        return Comparison(_strip_parens(lhs), op, [_strip_parens(rhs)])
    if _IDENT.match(part):
        name = part.strip("!() ")
        return Comparison(name, "", [], cond_name=name)
    return None


# Named constants of the file being read (``c_min_score`` -> ``580``), set by the detectors.
KNOWN: dict[str, str] = {}


def _value_words(v: str) -> str:
    if H.is_literal(v):
        return H.literal(v)
    known = KNOWN.get(v.strip().lower())
    words = H.expression(v)
    return f"{words} ({H.number(known)})" if known else words


def describe(cmp: Comparison, cond_names: dict[str, tuple[str, list[str]]]) -> str:
    """One comparison in words: 'account balance is more than 100,000'."""
    if cmp.cond_name:
        key = cmp.cond_name.upper()
        if key in cond_names:
            parent, vals = cond_names[key]
            meaning = _meaning(cmp.cond_name, parent)
            shown = " or ".join(H.literal(v) for v in vals)
            verb = "is not" if cmp.negated else "is"
            return f"{H.phrase(parent)} {verb} {shown} ({meaning})"
        words = H.phrase(cmp.cond_name)
        return f"not {words}" if cmp.negated else words
    bare = cmp.subject.replace("()", "")
    subject = H.expression(bare) if re.search(r"[*/+()]", bare) else H.phrase(bare)
    if cmp.op == "between":
        verb = "is not between" if cmp.negated else "is between"
        return f"{subject} {verb} {_value_words(cmp.values[0])} and {_value_words(cmp.values[1])}"
    if cmp.op == "in":
        vals = [_value_words(v) for v in cmp.values]
        shown = ", ".join(vals[:-1]) + f" or {vals[-1]}" if len(vals) > 1 else "".join(vals)
        verb = "is not one of" if cmp.negated else "is one of" if len(vals) > 1 else "is"
        return f"{subject} {verb} {shown}"
    verb = H.OPS.get(cmp.op, "is")
    if cmp.negated:
        verb = {"is": "is not", "is not": "is"}.get(verb, "not " + verb)
    return f"{subject} {verb} {_value_words(cmp.values[0])}"


def _meaning(name: str, parent: str) -> str:
    pw = set(H.words(parent))
    rest = [w for w in H.words(name) if w not in pw]
    return " ".join(rest) or H.phrase(name)


def sentence(parts: list[tuple[str, Comparison]], cond_names: dict[str, tuple[str, list[str]]]) -> str:
    out: list[str] = []
    i = 0
    while i < len(parts):
        joiner, cmp = parts[i]
        if joiner:
            out.append(joiner)
        key = cmp.cond_name.upper()
        if key in cond_names and not cmp.negated:
            # 'IF ACCT-CLOSED OR ACCT-FROZEN' -> 'account status is "C" or "F" (closed or frozen)'
            parent = cond_names[key][0]
            group = [cmp]
            while (i + 1 < len(parts) and parts[i + 1][0] == "or" and not parts[i + 1][1].negated
                   and cond_names.get(parts[i + 1][1].cond_name.upper(), ("",))[0] == parent):
                i += 1
                group.append(parts[i][1])
            if len(group) > 1:
                vals = [v for g in group for v in cond_names[g.cond_name.upper()][1]]
                means = " or ".join(_meaning(g.cond_name, parent) for g in group)
                out.append(f"{H.phrase(parent)} is {' or '.join(H.literal(v) for v in vals)} ({means})")
                i += 1
                continue
        out.append(describe(cmp, cond_names))
        i += 1
    return " ".join(out)


# ---- statements ------------------------------------------------------------------------

@dataclass
class Action:
    text: str = ""
    target: str = ""
    value: str = ""
    message: str = ""
    reject: bool = False


_MSG_TARGET = re.compile(r"(MSG|MESSAGE|ERR|ERROR|REASON|REJECT)", re.I)


def action(stmt: str, lang: str, cond_names: dict[str, tuple[str, list[str]]] | None = None) -> Action:
    """Describe the first statement of a branch."""
    s = " ".join(stmt.strip().rstrip(";.").split())
    if not s:
        return Action()
    cond_names = cond_names or {}
    m = re.match(r"raise_application_error\s*\(\s*(-?\d+)\s*,\s*'((?:[^']|'')*)'", s, re.I)
    if m:
        msg = m.group(2).replace("''", "'")
        return Action(f"reject with “{msg}” (error {m.group(1)})", message=msg, reject=True)
    m = re.match(r"(?:throw\s+new|raise)\s+([\w.]+)\s*\(\s*[f]?(['\"`])(.*?)\2", s)
    if m:
        return Action(f"reject with “{m.group(3)}”", message=m.group(3), reject=True)
    m = re.match(r"(?:throw|raise)\b", s)
    if m:
        return Action("reject the request", reject=True)
    if lang == "cobol":
        m = re.match(r"MOVE\s+('(?:[^']|'')*')\s+TO\s+([\w-]+)", s, re.I)
        if m and _MSG_TARGET.search(m.group(2)):
            msg = m.group(1)[1:-1]
            return Action(f"reject with “{msg}”", target=m.group(2), message=msg, reject=True)
        m = re.match(r"DISPLAY\s+'((?:[^']|'')*)'", s, re.I)
        if m:
            msg = m.group(1).strip()
            return Action(f"report “{msg}”", message=msg)
        m = re.match(r"MOVE\s+(.+?)\s+TO\s+([\w-]+(?:\s+[\w-]+)*)", s, re.I)
        if m:
            tgt = m.group(2).split()[0]
            return Action(f"set {H.phrase(tgt)} to {_value_words(m.group(1))}", tgt, m.group(1))
        m = re.match(r"COMPUTE\s+([\w-]+)(?:\s+ROUNDED)?\s*=\s*(.+)", s, re.I)
        if m:
            return Action(f"calculate {H.phrase(m.group(1))} as {H.expression(m.group(2))}",
                          m.group(1), m.group(2))
        m = re.match(r"(ADD|SUBTRACT)\s+(.+?)\s+(TO|FROM)\s+([\w-]+)", s, re.I)
        if m:
            verb = m.group(1).lower()
            return Action(f"{verb} {_value_words(m.group(2))} {m.group(3).lower()} {H.phrase(m.group(4))}",
                          m.group(4), m.group(2))
        m = re.match(r"SET\s+([\w-]+)\s+TO\s+TRUE", s, re.I)
        if m:
            key = m.group(1).upper()
            if key in cond_names:
                parent, vals = cond_names[key]
                return Action(f"set {H.phrase(parent)} to {H.literal(vals[0])} "
                              f"({_meaning(m.group(1), parent)})", parent, vals[0])
            return Action(f"mark as {H.phrase(m.group(1))}", m.group(1))
        m = re.match(r"(?:PERFORM|GO\s+TO|CALL)\s+'?([\w-]+)'?", s, re.I)
        if m:
            return Action(f"run {H.phrase(m.group(1))}", m.group(1))
        return Action()
    m = re.match(r"return\s+(.+)", s, re.I)
    if m:
        val = m.group(1).strip()
        pairs = re.findall(r"['\"](\w+)['\"]\s*:\s*('[^']*'|\"[^\"]*\"|[^,}]+)", val)
        if val.startswith("{") and pairs:
            shown = ", ".join(f"{k} {_value_words(v.strip())}" for k, v in pairs)
            return Action(f"return {shown}", "", val)
        return Action(f"return {_value_words(val)}", "", val)
    m = (re.match(r"([\w.$\[\]'\"]+)\s*(:=|\+=|-=|\*=|=)\s*(.+)", s)
         or re.match(r"(?:const|let|var|final|[\w<>\[\]]+)\s+([\w.$]+)\s*(:=|\+=|-=|\*=|=)\s*(.+)", s))
    if m and not m.group(3).startswith("="):
        tgt, op, val = m.group(1), m.group(2), m.group(3)
        if op == "+=":
            return Action(f"add {_value_words(val)} to {H.phrase(tgt)}", tgt, val)
        if op == "-=":
            return Action(f"subtract {_value_words(val)} from {H.phrase(tgt)}", tgt, val)
        if op == "*=":
            return Action(f"multiply {H.phrase(tgt)} by {_value_words(val)}", tgt, val)
        if _MSG_TARGET.search(tgt) and H.is_literal(val) and val[0] in "'\"":
            return Action(f"reject with {H.literal(val)}", tgt, val, message=val[1:-1], reject=True)
        return Action(f"set {H.phrase(tgt)} to {_value_words(val)}", tgt, val)
    m = re.match(r"([\w.$]+)\.(?:append|add|push|insert)\(\s*([\w.$]+)\s*(?:\((.*)\))?\s*\)$", s)
    if m:
        args = [a for a in re.findall(r"'[^']*'|\"[^\"]*\"|[^,\s]+", m.group(3) or "")
                if H.is_literal(a) or a.strip().lower() in KNOWN]
        shown = f" ({', '.join(_value_words(a) for a in args)})" if args else ""
        return Action(f"add {H.phrase(m.group(2))}{shown} to {H.phrase(m.group(1))}", m.group(1))
    m = re.match(r"([\w.$]+)\s*\(", s)
    if m and m.group(1).lower() not in ("if", "for", "while", "print", "console.log"):
        return Action(f"call {H.phrase(m.group(1))}", m.group(1))
    return Action()
