"""Data model: source files, strata, rules and the dig that holds them."""

from __future__ import annotations

from dataclasses import dataclass, field

THRESHOLD = "threshold"
STATUS = "status"
DATE = "date"
RATE = "rate"
VALIDATION = "validation"
LOOKUP = "lookup"
CONSTRAINT = "constraint"
CONSTANT = "constant"

KINDS = (THRESHOLD, STATUS, DATE, RATE, VALIDATION, LOOKUP, CONSTRAINT, CONSTANT)
KIND_LABEL = {
    THRESHOLD: "Threshold",
    STATUS: "Status code",
    DATE: "Date or period",
    RATE: "Rate",
    VALIDATION: "Validation",
    LOOKUP: "Lookup table",
    CONSTRAINT: "Constraint",
    CONSTANT: "Fixed value",
}
LEVELS = ("high", "medium", "low")
LEVEL_RANK = {"high": 0, "medium": 1, "low": 2}


@dataclass
class Line:
    """One physical source line split into code and comment (1-based ``no``)."""

    no: int
    code: str
    comment: str = ""


@dataclass
class SourceFile:
    rel: str
    lang: str
    lines: list[Line]
    n_lines: int
    stratum: str = ""
    offset: int = 0  # lines of earlier files in the same stratum

    @property
    def comments(self) -> dict[int, str]:
        return {ln.no: ln.comment for ln in self.lines if ln.comment.strip()}


@dataclass
class Rule:
    kind: str
    file: str
    line: int
    lang: str
    sentence: str
    code: str
    unit: str = ""
    subject: str = ""
    condition: str = ""
    action: str = ""
    constants: list[str] = field(default_factory=list)
    message: str = ""
    entries: list[tuple[str, str]] = field(default_factory=list)  # lookup table rows
    terms: list[str] = field(default_factory=list)
    domain: str = "Other"
    confidence: float = 0.5
    documented: bool = False
    documented_by: str = ""
    num: int = 0
    rid: str = ""
    stratum: str = ""
    stratum_no: int = 0
    x: float = 0.0  # position along the stratum, 0..1
    grid: str = ""
    rewritten: str = ""

    @property
    def level(self) -> str:
        if self.confidence >= 0.75:
            return "high"
        if self.confidence >= 0.5:
            return "medium"
        return "low"

    @property
    def where(self) -> str:
        return f"{self.file}:{self.line}"

    @property
    def text(self) -> str:
        return self.rewritten or self.sentence


@dataclass
class Stratum:
    name: str
    lang: str
    langs: list[str]
    files: list[SourceFile]
    lines: int
    no: int = 0
    rules: list[Rule] = field(default_factory=list)


@dataclass
class Dig:
    site: str
    files: list[SourceFile]
    strata: list[Stratum]
    rules: list[Rule]
    docs: list[str] = field(default_factory=list)
    skipped: int = 0
    warnings: list[str] = field(default_factory=list)
    min_level: str = "low"
    rewritten_by: str = ""

    @property
    def lines(self) -> int:
        return sum(f.n_lines for f in self.files)

    @property
    def undocumented(self) -> list[Rule]:
        return [r for r in self.rules if not r.documented]

    def count_level(self, level: str) -> int:
        return sum(1 for r in self.rules if r.level == level)

    def domains(self) -> list[tuple[str, list[Rule]]]:
        groups: dict[str, list[Rule]] = {}
        for r in self.rules:
            groups.setdefault(r.domain, []).append(r)
        return sorted(groups.items(), key=lambda kv: (kv[0] == "Other", -len(kv[1]), kv[0]))

    def langs(self) -> list[str]:
        seen: dict[str, int] = {}
        for f in self.files:
            seen[f.lang] = seen.get(f.lang, 0) + f.n_lines
        return [k for k, _ in sorted(seen.items(), key=lambda kv: -kv[1])]
