"""Language-agnostic reading: detect the language, split code from comments, name the units.

Every language is reduced to the same shape: a list of ``Line`` objects (code with comments
removed, the comment text kept for the documentation check) and a map from line number to
the enclosing unit (COBOL paragraph, PL/SQL procedure, method, function, table).
"""

from __future__ import annotations

import re

from rules_archaeologist.models import Line

EXTENSIONS = {
    ".cbl": "cobol", ".cob": "cobol", ".cpy": "cobol", ".cobol": "cobol", ".ccp": "cobol",
    ".pks": "plsql", ".pkb": "plsql", ".pls": "plsql", ".plsql": "plsql", ".prc": "plsql",
    ".fnc": "plsql", ".trg": "plsql", ".pck": "plsql",
    ".sql": "sql", ".ddl": "sql",
    ".java": "java", ".cs": "csharp", ".py": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".jsx": "javascript",
    ".ts": "javascript", ".tsx": "javascript",
}
LANG_NAME = {"cobol": "COBOL", "plsql": "PL/SQL", "sql": "SQL", "java": "Java", "csharp": "C#",
             "python": "Python", "javascript": "JavaScript"}
# Year each language appeared: older code sits deeper in the dig.
AGE = {"cobol": 1959, "sql": 1974, "plsql": 1991, "python": 1991, "java": 1995,
       "javascript": 1995, "csharp": 2000}
C_LIKE = ("java", "csharp", "javascript")
_PLSQL_HINT = re.compile(r"\b(CREATE\s+(OR\s+REPLACE\s+)?(PACKAGE|PROCEDURE|FUNCTION|TRIGGER)|"
                         r"BEGIN\b[\s\S]*\bEND\s*;)", re.I)


def detect(path: str, text: str) -> str | None:
    """Language for a file name (and content, to tell PL/SQL from plain SQL)."""
    dot = path.rfind(".")
    lang = EXTENSIONS.get(path[dot:].lower()) if dot >= 0 else None
    if lang == "sql" and _PLSQL_HINT.search(text[:200_000]):
        return "plsql"
    return lang


def _is_fixed_cobol(raw: list[str]) -> bool:
    """Fixed-format COBOL has a sequence area: columns 1-6 digits or blanks, col 7 indicator."""
    sample = [r for r in raw if r.strip()][:40]
    if not sample:
        return True
    hits = sum(1 for r in sample if len(r) > 7 and (r[:6].isdigit() or r[:6].strip() == "")
               and r[6] in " *-/Dd")
    return hits >= len(sample) * 0.6


def _split_cobol(raw: list[str]) -> list[Line]:
    fixed = _is_fixed_cobol(raw)
    out = []
    for i, r in enumerate(raw, 1):
        if fixed and len(r) > 6:
            ind = r[6]
            body = r[7:72]
            if ind in "*/":
                out.append(Line(i, "", body.strip()))
                continue
        else:
            body = r
        code, _, comment = body.partition("*>")
        out.append(Line(i, code.rstrip(), comment.strip()))
    return out


def _split_generic(raw: list[str], lang: str) -> list[Line]:
    """Strip comments outside string literals with a small state machine."""
    line_c = "--" if lang in ("sql", "plsql") else "#" if lang == "python" else "//"
    block = lang != "python"
    quotes = "'" if lang in ("sql", "plsql") else "'\"`"
    out: list[Line] = []
    in_block = False
    for i, r in enumerate(raw, 1):
        code: list[str] = []
        comment: list[str] = []
        j, n = 0, len(r)
        quote = ""
        while j < n:
            ch = r[j]
            if in_block:
                end = r.find("*/", j)
                if end < 0:
                    comment.append(r[j:])
                    j = n
                else:
                    comment.append(r[j:end])
                    j = end + 2
                    in_block = False
                continue
            if quote:
                code.append(ch)
                if ch == "\\" and lang not in ("sql", "plsql") and j + 1 < n:
                    code.append(r[j + 1])
                    j += 2
                    continue
                if ch == quote:
                    quote = ""
                j += 1
                continue
            if ch in quotes:
                quote = ch
                code.append(ch)
                j += 1
                continue
            if r.startswith(line_c, j):
                comment.append(r[j + len(line_c):])
                break
            if block and r.startswith("/*", j):
                in_block = True
                j += 2
                continue
            code.append(ch)
            j += 1
        out.append(Line(i, "".join(code).rstrip(),
                        " ".join(c.strip(" *") for c in comment if c.strip(" *"))))
    return out


def split_lines(text: str, lang: str) -> list[Line]:
    raw = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if raw and raw[-1] == "":
        raw.pop()
    if lang == "cobol":
        return _split_cobol(raw)
    return _split_generic(raw, lang)


_STRING = re.compile(r"'(?:[^'\\]|\\.|'')*'|\"(?:[^\"\\]|\\.)*\"|`[^`]*`")


def mask_strings(code: str) -> str:
    """Replace string literal contents with underscores (same length) so searches skip them."""
    return _STRING.sub(lambda m: m.group(0)[0] + "_" * (len(m.group(0)) - 2) + m.group(0)[-1], code)


_COBOL_UNIT = re.compile(r"^ {0,4}([A-Z0-9][A-Z0-9-]*)(\s+SECTION)?\s*\.\s*$", re.I)
_COBOL_NOT_UNIT = {"PROCEDURE", "DATA", "WORKING-STORAGE", "FILE", "LINKAGE", "IDENTIFICATION",
                   "ENVIRONMENT", "CONFIGURATION", "INPUT-OUTPUT", "FILE-CONTROL", "EXIT",
                   "GOBACK", "STOP", "END-IF", "END-EVALUATE", "END-PERFORM", "CONTINUE"}
_COBOL_PROGRAM = re.compile(r"PROGRAM-ID\.\s*([A-Z0-9-]+)", re.I)
_PLSQL_UNIT = re.compile(r"\b(PROCEDURE|FUNCTION|TRIGGER|PACKAGE\s+BODY|PACKAGE|TABLE|VIEW)\s+"
                         r"(?:IF\s+NOT\s+EXISTS\s+)?([\w$#.\"]+)", re.I)
_C_UNIT = re.compile(
    r"^\s*(?:(?:public|private|protected|internal|static|final|virtual|override|async|abstract|"
    r"sealed|export|default|synchronized)\s+)*(?:[\w<>\[\],.?]+\s+)?(\w+)\s*\([^;{}]*\)\s*"
    r"(?:throws\s+[\w.,\s]+)?\{?\s*$")
_C_CLASS = re.compile(r"\b(?:class|interface|enum|record)\s+(\w+)")
_JS_FN = re.compile(r"\bfunction\s*\*?\s*(\w+)|\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?"
                    r"(?:function\b|\([^)]*\)\s*=>|\w+\s*=>)")
_PY_UNIT = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+(\w+)")
_KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "new", "else", "using", "lock",
             "foreach", "do", "try", "when", "sizeof", "typeof", "function"}


def units(lines: list[Line], lang: str) -> dict[int, str]:
    """Map every line number to the name of the unit it sits in (empty before the first)."""
    out: dict[int, str] = {}
    cur = ""
    cls = ""
    for ln in lines:
        code = mask_strings(ln.code)
        name = ""
        if lang == "cobol":
            m = _COBOL_PROGRAM.search(code)
            if m:
                name = m.group(1).upper()
            else:
                m = _COBOL_UNIT.match(code)
                if m and m.group(1).upper() not in _COBOL_NOT_UNIT and not m.group(1).isdigit():
                    name = m.group(1).upper()
        elif lang in ("sql", "plsql"):
            m = _PLSQL_UNIT.search(code)
            if m and not re.search(r"\bEND\b", code[: m.start()], re.I):
                name = m.group(2).strip('"')
        elif lang == "python":
            m = _PY_UNIT.match(code)
            if m:
                name = m.group(1)
        else:
            m = _C_CLASS.search(code)
            if m:
                cls = m.group(1)
            m2 = _JS_FN.search(code) if lang == "javascript" else None
            if m2:
                name = m2.group(1) or m2.group(2)
            else:
                m = _C_UNIT.match(code)
                if m and m.group(1) not in _KEYWORDS and m.group(1) != cls:
                    name = m.group(1)
        if name:
            cur = name
        out[ln.no] = cur
    return out
