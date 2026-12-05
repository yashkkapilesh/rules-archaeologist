"""Turn code into plain English: identifiers into words, operators into phrases,
literals into readable values, and words into a business domain.

All of it is table-driven so contributors can extend the vocabulary without touching
the detectors (see CONTRIBUTING.md).
"""

from __future__ import annotations

import re

ABBREVIATIONS = {
    "acct": "account", "acc": "account", "bal": "balance", "amt": "amount", "cust": "customer",
    "dt": "date", "pct": "percent", "perc": "percent", "cd": "code", "stat": "status",
    "sts": "status", "txn": "transaction", "trx": "transaction", "trans": "transaction",
    "qty": "quantity", "nbr": "number", "num": "number", "no": "number", "int": "interest",
    "rt": "rate", "lmt": "limit", "lim": "limit", "max": "maximum", "min": "minimum",
    "chg": "charge", "svc": "service", "prem": "premium", "pymt": "payment", "pmt": "payment",
    "yr": "year", "yrs": "years", "mo": "month", "mos": "months", "mth": "month",
    "mths": "months", "ln": "loan", "appl": "application", "app": "application",
    "addr": "address", "dob": "date of birth", "emp": "employment", "prod": "product",
    "ccy": "currency", "curr": "current", "prev": "previous", "ind": "indicator",
    "flg": "flag", "tot": "total", "desc": "description", "msg": "message", "err": "error",
    "cr": "credit", "od": "overdraft", "avail": "available", "crd": "card", "scr": "score",
    "lvl": "level", "seg": "segment", "maint": "maintenance", "intl": "international",
    "dom": "domestic", "wd": "withdrawal", "wdl": "withdrawal", "dep": "deposit",
    "ltv": "loan-to-value", "dti": "debt-to-income", "apr": "APR", "apy": "APY", "atm": "ATM",
    "pmi": "PMI", "ctr": "CTR", "kyc": "KYC", "id": "ID", "ssn": "SSN", "us": "US", "eu": "EU",
    "qtr": "quarter", "ytd": "year-to-date", "freq": "frequency", "cnt": "count",
    "ctry": "country", "cntry": "country", "elig": "eligibility", "approv": "approval",
}
# Prefixes that carry scope, not meaning: WS-ACCT-BAL, p_amount, v_rate, l_score, gTotal.
PREFIXES = {"ws", "wk", "ls", "lk", "l", "p", "v", "g", "c", "k", "m", "i", "o", "io", "in",
            "out", "lv", "gv", "pi", "po", "w"}
TECHNICAL = {"i", "j", "k", "n", "x", "y", "idx", "index", "len", "length", "size", "eof",
             "sqlcode", "sqlstate", "rc", "retcode", "errno", "ptr", "pointer", "buffer",
             "buf", "iter", "tmp", "temp", "loop", "counter", "rowcount", "cursor", "fetch",
             "file", "offset", "debug", "trace", "log", "logger", "retry", "retries",
             "timeout", "port", "host", "url", "http", "thread", "pid", "line", "col", "row",
             "page", "batch", "chunk", "byte", "bytes", "char", "argc", "argv", "this", "self"}
NULLS = {"null", "none", "undefined", "nil", "true", "false", "empty", "spaces", "space",
         "zero", "zeros", "zeroes", "low-values", "high-values", "''", '""'}

# Domain lexicon: the first matching domain with the most hits wins.
DOMAINS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Interest and rates", ("interest", "rate", "apr", "apy", "yield", "dividend", "bonus")),
    ("Fees and charges", ("fee", "fees", "charge", "charges", "penalty", "waiver", "waive",
                          "maintenance", "surcharge", "commission")),
    ("Credit and lending", ("credit", "loan", "score", "debt-to-income", "loan-to-value",
                            "collateral", "mortgage", "principal", "underwriting", "decision",
                            "approval", "risk", "pmi", "unsecured", "employment", "income")),
    ("Payments and transfers", ("payment", "payments", "transfer", "withdrawal", "deposit",
                                "transaction", "late", "due", "overdue", "atm", "wire",
                                "amount", "payee", "hold", "international",
                                "wires", "callback", "channel")),
    ("Overdraft and limits", ("overdraft", "limit", "cap", "ceiling", "exposure")),
    ("Customer eligibility", ("age", "tier", "segment", "kyc", "applicant",
                              "country", "resident", "student", "senior", "identity",
                              "passport", "document", "documents", "eligibility",
                              "tenure")),
    ("Account lifecycle", ("status", "dormant", "closed", "frozen", "active",
                           "open", "opened", "inactivity", "term")),
    ("Orders and pricing", ("order", "price", "discount", "quantity", "shipping", "tax",
                            "invoice", "product", "coupon", "cart")),
    ("Claims and policies", ("claim", "policy", "premium", "deductible", "coverage",
                             "insured", "benefit")),
)
DATE_WORDS = {"day", "days", "month", "months", "year", "years", "date", "age", "term", "week",
              "weeks", "hours", "minutes", "late", "since", "tenure", "period", "expiry",
              "expires", "validity", "aging", "overdue", "inactivity"}
RATE_WORDS = {"rate", "percent", "factor", "multiplier", "ratio", "apr", "apy", "weight",
              "debt-to-income", "loan-to-value", "yield", "premium"}

OPS = {
    ">": "is more than", ">=": "is at least", "<": "is below", "<=": "is at most",
    "=": "is", "==": "is", "===": "is", "!=": "is not", "<>": "is not", "!==": "is not",
    "^=": "is not", "between": "is between", "in": "is one of", "not in": "is not one of",
}
INVERT = {">": "<", ">=": "<=", "<": ">", "<=": ">=", "=": "=", "==": "==", "===": "===",
          "!=": "!=", "<>": "<>", "!==": "!==", "^=": "^="}

_SPLIT = re.compile(r"[-_.\s]+|(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def words(identifier: str) -> list[str]:
    """'WS-ACCT-BAL' -> ['account', 'balance']; 'p_creditScore' -> ['credit', 'score']."""
    ident = identifier.strip().strip(":").strip('"')
    ident = re.sub(r"^(this|self|new|old|rec|r|row)\.", "", ident, flags=re.I)
    ident = re.sub(r"^:(new|old)\.", "", ident, flags=re.I)
    ident = ident.replace("()", "")
    if "." in ident:
        obj, _, last = ident.rpartition(".")
        if last.lower() in ("size", "length", "count", "len"):
            return ["number", "of", *words(obj)]
        ident = last
    ident = re.sub(r"^get(?=[A-Z_])", "", ident)
    parts = [p for p in _SPLIT.split(ident) if p]
    low = [p.lower() for p in parts]
    while len(low) > 1 and (low[0] in PREFIXES or low[0].isdigit()):
        low.pop(0)
    out: list[str] = []
    for w in low:
        exp = ABBREVIATIONS.get(w, w)
        out.extend(exp.split(" ") if " " in exp else [exp])
    return out


def phrase(identifier: str) -> str:
    return " ".join(words(identifier))


def is_technical(identifier: str) -> bool:
    ws = words(identifier)
    if not ws:
        return True
    if len(ws) == 1 and (ws[0] in TECHNICAL or len(ws[0]) == 1):
        return True
    return any(w in ("eof", "sqlcode", "sqlstate", "cursor", "buffer", "retry", "timeout",
                     "debug", "logger", "pointer") for w in ws) or (
        "file" in ws and "status" in ws)


def domain_of(terms: list[str]) -> str:
    best, score = "Other", 0
    terms = [t.lower() for t in terms]
    for name, vocab in DOMAINS:
        hits = sum(1 for t in terms if t in vocab)
        if hits > score:
            best, score = name, hits
    return best


def has_business_term(terms: list[str]) -> bool:
    return any(t.lower() in vocab for t in terms for _, vocab in DOMAINS)


def number(text: str) -> str:
    """'5000' -> '5,000'; '0.0125' -> '0.0125'; '12.00' -> '12.00'; '-20010' unchanged."""
    t = text.strip().lstrip("+")
    m = re.fullmatch(r"(-?)(\d+)(\.\d+)?", t)
    if not m:
        return t
    sign, whole, frac = m.group(1), m.group(2), m.group(3) or ""
    if len(whole) > 4 or (len(whole) == 4 and not 1900 <= int(whole) <= 2099):
        whole = f"{int(whole):,}"
    return sign + whole + frac


def percent(text: str) -> str:
    """'0.0125' -> '1.25%' for values below 1, else ''."""
    try:
        v = float(text)
    except ValueError:
        return ""
    if 0 < v < 1:
        p = round(v * 100, 4)
        return f"{p:g}%"
    return ""


def literal(text: str) -> str:
    """Render a code literal for a sentence: numbers grouped, strings in curly quotes."""
    t = text.strip()
    if len(t) >= 2 and t[0] in "'\"`" and t[-1] == t[0]:
        inner = t[1:-1].replace("''", "'")
        return f"“{inner}”"
    m = re.fullmatch(r"(?:DATE\s*)?'(\d{4}-\d{2}-\d{2})'", t, re.I)
    if m:
        return m.group(1)
    return number(t)


def is_literal(text: str) -> bool:
    t = text.strip()
    if re.fullmatch(r"[-+]?\d+(\.\d+)?[dDfFmMlL]?", t):
        return True
    if len(t) >= 2 and t[0] in "'\"`" and t[-1] == t[0]:
        return True
    return bool(re.fullmatch(r"(?:DATE\s*'[^']*'|TO_DATE\s*\([^)]*\))", t, re.I))


def clean_number(text: str) -> str:
    return re.sub(r"[dDfFmMlL]$", "", text.strip())


_FUNCS = (
    (r"MONTHS_BETWEEN\s*\(\s*(?:SYSDATE|CURRENT_DATE)\s*,\s*([\w.$]+)\s*\)", r"months since \1"),
    (r"\b(?:TRUNC|NVL|NULLIF|ROUND)\s*\(\s*([\w.$]+)\s*(?:,[^()]*)?\)", r"\1"),
    (r"(?<![\w)])0\s+-\s+", "minus "),
    (r"\bGREATEST\s*\(", "the greater of ("),
    (r"\bLEAST\s*\(", "the lesser of ("),
)


def expression(expr: str) -> str:
    """Rewrite a small arithmetic expression with identifiers as words.

    'WS-BAL * WS-INT-RATE / 12' -> 'balance × interest rate ÷ 12'.
    """
    def ident(m: re.Match[str]) -> str:
        tok = m.group(0)
        if re.fullmatch(r"\d+(\.\d+)?", tok):
            return number(tok)
        if tok.upper() in ("ROUNDED", "AND", "OR", "NOT", "THEN"):
            return tok.lower()
        return phrase(tok)

    s = expr
    for pat, rep in _FUNCS:
        s = re.sub(pat, rep, s, flags=re.I)
    saved: list[str] = []

    def keep(m: re.Match[str]) -> str:
        saved.append(literal(m.group(0)))
        return f"\x00{len(saved) - 1}\x00"

    s = re.sub(r"'[^']*'|\"[^\"]*\"", keep, s)
    s = re.sub(r"(?<![\w“])[A-Za-z_:][\w$#.:]*(?:-[A-Za-z][A-Za-z0-9]*)*|\d+(?:\.\d+)?", ident, s)
    s = s.replace("*", "\u00d7").replace("/", "\u00f7")
    s = re.sub(r"\x00(\d+)\x00", lambda m: saved[int(m.group(1))], s)
    return " ".join(s.split())
