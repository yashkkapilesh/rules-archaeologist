"""The words every surface shares: the finding, its context and the key figures."""

from __future__ import annotations

from rules_archaeologist.fmt import join_words, plural
from rules_archaeologist.langs import LANG_NAME
from rules_archaeologist.models import Dig


def finding_parts(d: Dig) -> tuple[str, str]:
    """('We found 50 undocumented business rules', 'in legacy-bank') style headline parts."""
    n, u = len(d.rules), len(d.undocumented)
    if not d.files:
        return "No legacy code found", "nothing to dig"
    if n == 0:
        return "No business rules surfaced", f"in {d.site}"
    if u == 0:
        return f"All {plural(n, 'business rule')} are written down", f"in {d.site}"
    return f"We found {plural(u, 'undocumented business rule')}", f"in {d.site}"


def finding(d: Dig) -> str:
    head, tail = finding_parts(d)
    return f"{head} {tail}".strip()


def langs(d: Dig) -> list[str]:
    return [LANG_NAME.get(x, x) for x in d.langs()]


def context(d: Dig) -> str:
    if not d.files:
        return "No COBOL, PL/SQL, SQL, Java, C#, Python or JavaScript files were found at that path."
    n = len(d.rules)
    doms = [name for name, _ in d.domains() if name != "Other"]
    where = f"{plural(len(d.files), 'file')} and {d.lines:,} lines of {join_words(langs(d))}"
    if n == 0:
        return f"Dug through {where}. No conditional, table or constant looked like a business rule."
    deepest = max(d.strata, key=lambda s: (len(s.rules), -s.no))
    written = len(d.rules) - len(d.undocumented)
    docs = (f"{written} written down in comments or {plural(len(d.docs), 'document')}" if d.docs
            else f"{written} written down in nearby comments")
    return (f"Dug through {where}: {plural(n, 'rule')} in {plural(len(doms), 'domain')}, "
            f"{d.count_level('high')} with high confidence. {docs}. The richest layer is "
            f"{deepest.name} with {plural(len(deepest.rules), 'find')}.")


def figures(d: Dig) -> list[tuple[str, str]]:
    return [
        (str(len(d.rules)), "rules found"),
        (str(len(d.undocumented)), "undocumented"),
        (str(d.count_level("high")), "high confidence"),
        (str(len(d.files)), "files"),
        (f"{d.lines:,}", "lines dug"),
    ]
