# rules-archaeologist

rules-archaeologist digs the business rules out of legacy code. Point it at a COBOL, PL/SQL,
SQL, Java, C#, Python or JavaScript codebase and it writes a plain-English rules catalogue,
every rule with its file and line, a confidence score and a flag for whether anyone ever wrote
it down. It is for business analysts and PMs on modernisation projects whose rules live in
nobody's head but the code's.

[![CI](https://github.com/yashkkapilesh/rules-archaeologist/actions/workflows/ci.yml/badge.svg)](https://github.com/yashkkapilesh/rules-archaeologist/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![business rules: 66 rules · 60 undocumented](https://img.shields.io/badge/business%20rules-66%20rules%20%C2%B7%2060%20undocumented-C2663B)](examples/output/catalogue.md)

![Share card: 60 undocumented business rules, with the codebase drawn as a dig section of seven layers and numbered finds](examples/output/card.svg)

![The HTML report: the finding on a terracotta band, the key figures and the dig section](docs/report.png)

## What's New

- **v0.1.0 (2026-12-05)**: first release. CLI, Agent Skill, detectors for seven languages,
  COBOL copybook status codes, SQL CHECK constraints, lookup tables, plain-English sentences
  with confidence, documentation check, HTML report, Markdown and CSV catalogue, SVG share
  card, badge, CI gate, optional BYOK LLM rewrite. See the [CHANGELOG](CHANGELOG.md).

## Why

On every modernisation project someone has to answer "what does the old system actually do?"
The answer is spread over COBOL paragraphs, PL/SQL packages, CHECK constraints and a wiki page
last edited in 2011. Reading it by hand takes weeks, and the rules that matter most (the fee
cap, the dormancy cut-off, the credit score floor) are exactly the ones nobody documented.

rules-archaeologist reads the code deterministically. It finds every condition that compares
a business field to a constant, every status code, lookup table, validation message, rate and
database constraint, writes each one as a sentence a non-programmer can check, and tells you
which ones appear in no comment and no document.

## Quickstart

```bash
pipx install rules-archaeologist     # or: pip install rules-archaeologist (Python 3.10+, zero dependencies)
rules-archaeologist demo             # keyless demo on a bundled legacy bank
rules-archaeologist dig path/to/legacy --out-dir dig-report
open dig-report/report.html
```

From source:

```bash
git clone https://github.com/yashkkapilesh/rules-archaeologist && cd rules-archaeologist
pip install -e .
rules-archaeologist dig examples/legacy-bank
# or without installing:
PYTHONPATH=src python -m rules_archaeologist demo
```

## Sample output

Real output of `rules-archaeologist demo --limit 3` (excerpt; the full run is in
[examples/output/dig.txt](examples/output/dig.txt)):

```text
rules-archaeologist  legacy-bank  COBOL, PL/SQL, Java, C#, SQL, Python

We found 60 undocumented business rules in legacy-bank
Dug through 9 files and 380 lines of COBOL, PL/SQL, Java, C#, SQL and Python: 66
rules in 7 domains, 53 with high confidence. 6 written down in comments or 1
document. The richest layer is plsql/packages with 19 finds.

  Layer Folder                            Language       Lines  Finds  Undoc
  1     csharp/online                     C#                30      4      4
  2     java/kyc                          Java              45      4      4
  3     etl                               Python            24      6      6
  4     plsql/packages                    PL/SQL           119     19     16
  5     sql/schema                        SQL               25      8      8
  6     cobol/batch                       COBOL            115     18     15
  7     cobol/copybooks                   COBOL             22      7      7

Credit and lending  (14)
     7*G2   When annual income is more than 200,000 and number of documents is
            below 2, reject with “High-income applicants need two proofs of
            income”.
            java/kyc/KycValidator.java:23  high  validation
     8*I2   Credit score ÷ 100 chooses the outcome by a table: 8 → “LOW”; 7 →
            “MEDIUM”; 6 → “HIGH”; anything else → “DECLINE”.
            java/kyc/KycValidator.java:34  high  lookup
  ...
```

The report draws the codebase as a dig: each folder a layer of earth, the newest languages at
the surface and COBOL at the bottom, every rule a numbered find on the excavation grid. Solid
tags are undocumented; open tags are written down somewhere.

![The dig section: seven layers from csharp/online down to cobol/copybooks with 66 numbered finds](docs/dig.png)

Below it, the finds register lists every rule by business domain with the code it came from.
Every run can also write the [Markdown catalogue](examples/output/catalogue.md), a
[CSV](examples/output/rules.csv) for a spreadsheet or backlog import,
[JSON](examples/output/rules.json), the share card ([SVG](examples/output/card.svg), 1200x630,
fonts embedded) and a badge:

```markdown
![business rules: 66 rules · 60 undocumented](https://img.shields.io/badge/business%20rules-66%20rules%20%C2%B7%2060%20undocumented-C2663B)
```

## How it works

1. **Walk** the folder. Files are recognised by extension (`.cbl .cob .cpy`, `.pkb .pks .pls`,
   `.sql`, `.java`, `.cs`, `.py`, `.js .ts`); `.sql` files with packages or procedures are read
   as PL/SQL. Comments are set aside (kept for the documentation check), string literals are
   masked while searching, and each line is tagged with its unit: COBOL paragraph, PL/SQL
   procedure, method, function or table.
2. **Dig** with detectors:

   | Detector | Looks for | Records |
   |---|---|---|
   | `conditional` | IF / ELSIF / WHEN / if / elif | a business field compared to a constant, status code, date or another business field, with the action it triggers |
   | `evaluate-case` | EVALUATE / CASE / switch / DECODE | two or more literal branches that pick a value, as a lookup table |
   | `level-88` | COBOL 88-level names | `88 ACCT-DORMANT VALUE 'D'` read as a definition, and resolved wherever it is used (copybooks are shared) |
   | `check-constraint` | SQL `CHECK (...)` | a column's allowed values |
   | `validation` | `raise_application_error`, `throw`, `raise`, error MOVE/DISPLAY | the message input is rejected with, merged into its condition |
   | `lookup-map` | dict / object / `Map.of` literals | three or more literal pairs in a business-named table |
   | `rate-fixed` | COMPUTE, `:=`, `=`, VALUE, CONSTANT | rates (decimals below 1 or rate-like names) and other fixed numbers in business arithmetic |

   Loop counters, EOF flags, file status, null checks and other technical comparisons are
   dropped.
3. **Translate** each find into a templated sentence. Identifiers become words through an
   abbreviation table (`WS-ACCT-BAL` is "account balance", `p_dti` is "debt-to-income"),
   operators become phrases (`NOT LESS THAN 65` is "is at least 65"), named constants are
   resolved (`c_min_score` reads "minimum score (580)").
4. **Score** confidence from 0 to 1:

   | Signal | Effect |
   |---|---|
   | Kind of find | constraint 0.86, validation 0.80, lookup 0.78, rate 0.66, condition 0.62, fixed value 0.40 |
   | Business words in the names (balance, fee, rate, score, status...) | +0.12 |
   | A clear action (set, calculate, reject, run) | +0.06 |
   | A named fixed value (`CONSTANT`, `VALUE`) | +0.10 |
   | A condition without any constant | -0.12 |
   | A technical subject (counter, cursor, file status) | -0.25 |

   High is 0.75 or more, medium 0.50 or more, low below.
5. **Check documentation.** A rule is written down when a comment within three lines above it,
   or one line of any Markdown or text file in the folder, mentions its constant and one of its
   business words. Everything else is undocumented.
6. **Lay out the dig.** Each folder is a layer, ordered by the age of its main language
   (COBOL 1959 at the bottom, C# 2000 at the top). Finds are numbered top to bottom and get a
   grid reference (column A to L by position in the layer, row by layer).

Same code in, same catalogue out. No model is involved unless you ask for one.

## CLI

```text
rules-archaeologist dig PATH [-f text|md|json|csv|html|svg|badge] [-o FILE] [--out-dir DIR]
                             [--min-confidence low|medium|high] [--exclude TEXT]...
                             [--site NAME] [--limit N] [--max-undocumented N] [--no-color] [-q]
                             [--llm] [--llm-dry-run] [--provider auto|anthropic|openai|ollama]
                             [--model NAME]
rules-archaeologist demo     [same options]
rules-archaeologist detectors
```

- `--out-dir` writes `report.html`, `catalogue.md`, `rules.json`, `rules.csv`, `card.svg`,
  `badge.md` and `dig.txt`.
- `--max-undocumented N` exits 1 when more than N rules are undocumented, so a modernisation
  repo can keep its rule catalogue honest in CI.
- Exit codes: `0` ok, `1` gate failed, `2` usage or input error.

## Use it from your AI agent

The [Agent Skill](skill/rules-archaeologist/SKILL.md) tells the agent to run the deterministic
CLI and then write commentary: undocumented money and eligibility rules to confirm with the
business, conflicts between layers, likely noise and where to start.

| Harness | Install |
|---|---|
| Claude Code | `cp -r skill/rules-archaeologist ~/.claude/skills/` |
| Codex CLI | reference `skill/rules-archaeologist/SKILL.md` from your `AGENTS.md` |
| Cursor | add `skill/rules-archaeologist/SKILL.md` as a project rule |
| Gemini CLI | reference `skill/rules-archaeologist/SKILL.md` from your `GEMINI.md` |

Then ask: *"What business rules does the code in legacy/ implement, and which are undocumented?"*

## Why not a chatbot, or a static analyser?

Pasting COBOL into a chatbot gives a fluent summary that changes on every run, skips the rules
it found boring and cannot say which line a rule came from. Commercial mining suites do this
well and cost a project budget. Static analysers and linters look for bugs, not business
meaning. rules-archaeologist is free, local and deterministic: every sentence points at a file
and line you can open, every confidence score has its reasons, and the same code always gives
the same catalogue, so a BA can diff it between releases.

## Privacy

- Runs entirely on your machine. No login, no telemetry, no network calls by default. Your code
  is read, never executed or uploaded.
- The HTML report is self-contained, has no JavaScript and loads nothing remote.
- `--llm` is opt-in. It sends **only** each rule's templated sentence and its code excerpt (the
  matching lines, at most 400 characters) to reword the sentence. File paths, comments, other
  code and documents are never sent; `--llm-dry-run` prints the exact payload. A rewrite that
  drops any number or quoted value is discarded. Keys come from env vars and are never stored.

## Configuration

| Setting | How |
|---|---|
| What to skip | `--exclude tests/ --exclude generated/` (hidden, vendor, build and `node_modules` folders are skipped already) |
| Noise level | `--min-confidence medium` |
| Documentation | put Markdown or text files (old wiki exports, specs) inside the folder you dig |
| Vocabulary | abbreviations, scope prefixes and domain words are tables in `humanize.py` (see [CONTRIBUTING](CONTRIBUTING.md)) |
| LLM provider | `ANTHROPIC_API_KEY` (built-in default model), or `OPENAI_API_KEY` + `OPENAI_BASE_URL` + `--model`, or `OLLAMA_HOST` + `--model`; override with `RULES_ARCHAEOLOGIST_MODEL` |

## Roadmap

- WHERE clauses in embedded SQL and cursor declarations as rules
- RPG, Natural and ABAP readers
- Conflict detection: the same field with different constants in different layers
- A user vocabulary file (`--vocab terms.json`) for site-specific abbreviations
- Catalogue diff between two releases

## Contributing

New detectors, languages and abbreviations are small, welcome PRs. See
[CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md) and
[SECURITY.md](SECURITY.md). To record a terminal demo, run `vhs docs/demo.tape`
([vhs](https://github.com/charmbracelet/vhs)).

## Part of the PM tools family

Free, local-first, deterministic tools for product people:

- [momtest-lint](https://github.com/yashkkapilesh/momtest-lint): grades the interviewer, not the interview: a deterministic Interviewer Score for customer-interview transcripts
- [contradiction-miner](https://github.com/yashkkapilesh/contradiction-miner): research synthesis that surfaces disagreement instead of averaging it away
- [pulse](https://github.com/yashkkapilesh/pulse): what the internet said about your product in the last 30 days, as a weekly digest
- [churn-autopsy](https://github.com/yashkkapilesh/churn-autopsy): a cause-of-death certificate and coroner's report for every customer you lost
- [interview-copilot](https://github.com/yashkkapilesh/interview-copilot): a quiet Chrome side-panel co-pilot for live interviews, with a coverage heatmap
- [prdroast](https://github.com/yashkkapilesh/prdroast): roast my PRD: a deterministic 12-dimension critic with a shareable score card
- [reqlint](https://github.com/yashkkapilesh/reqlint): ESLint for requirements: 25 EARS/INCOSE rules, SARIF, GitHub Action and VS Code extension
- [spec-bridge](https://github.com/yashkkapilesh/spec-bridge): compiles a PRD into GitHub Spec Kit / OpenSpec specs with EARS criteria and a gap report
- [receipts](https://github.com/yashkkapilesh/receipts): an evidence-graded PRD: every claim tagged and linked to its source
- [edge-oracle](https://github.com/yashkkapilesh/edge-oracle): the unhappy-path generator: a ranked edge-case matrix and Gherkin from a user story
- [spec-drift](https://github.com/yashkkapilesh/spec-drift): did we build what we specified? spec fidelity for every pull request
- [trace-graph](https://github.com/yashkkapilesh/trace-graph): why does this feature exist? quote-to-release traceability over a local graph
- [rice-calibrate](https://github.com/yashkkapilesh/rice-calibrate): a forecasting score for PMs: how well your RICE estimates matched reality
- [hippo-detector](https://github.com/yashkkapilesh/hippo-detector): roadmap provenance: which items came from evidence and which from the loudest voice
- [premortem](https://github.com/yashkkapilesh/premortem): a red-team panel of five personas for every bet, with a kill memo
- [roadmap-timemachine](https://github.com/yashkkapilesh/roadmap-timemachine): churn analytics for roadmaps: slips, thrash and zombie items over time
- [statusd](https://github.com/yashkkapilesh/statusd): cross-tool status diffs: one update in three registers with a red/amber/green flag
- [decision-ledger](https://github.com/yashkkapilesh/decision-ledger): product decision records detected from Slack and kept in a ledger
- [meeting-receipt](https://github.com/yashkkapilesh/meeting-receipt): the cost and outcome of every meeting, from your calendar
- [alignment-radar](https://github.com/yashkkapilesh/alignment-radar): a misalignment heatmap: do we actually agree on the strategy?
- [exec-lens](https://github.com/yashkkapilesh/exec-lens): any doc rewritten as an exec brief, a sales FAQ and a risk view
- [ab-sanity](https://github.com/yashkkapilesh/ab-sanity): would your A/B test survive a stats reviewer?
- [track-audit](https://github.com/yashkkapilesh/track-audit): tracking plan versus code: missing, unplanned and renamed events
- [metric-tree](https://github.com/yashkkapilesh/metric-tree): north-star decomposition with every leaf checked against real events
- [launch-gate](https://github.com/yashkkapilesh/launch-gate): launch readiness checks in CI, with a go/no-go board
- [post-launch-review](https://github.com/yashkkapilesh/post-launch-review): an open post-launch evaluation: targets hit or missed, keep, iterate or kill
- [screen2process](https://github.com/yashkkapilesh/screen2process): as-is processes and BPMN from screen recordings and click logs
- [uat-runner](https://github.com/yashkkapilesh/uat-runner): from acceptance criteria to a recorded UAT run and an evidence pack
- [rules-archaeologist](https://github.com/yashkkapilesh/rules-archaeologist): **this repo**
- [change-impact](https://github.com/yashkkapilesh/change-impact): BRD diff and blast radius across stories, tests and APIs
- [pm-wrapped](https://github.com/yashkkapilesh/pm-wrapped): your year in product, as a deck of story cards
- [pm-bench](https://github.com/yashkkapilesh/pm-bench): an open benchmark of LLMs on PM work
- [product-sense-daily](https://github.com/yashkkapilesh/product-sense-daily): a daily product-sense puzzle
- [pm-interview-gym](https://github.com/yashkkapilesh/pm-interview-gym): mock PM interviews with rubric scoring
- [product-md](https://github.com/yashkkapilesh/product-md): product.md and a Product Context MCP server: the anchor standard


If rules-archaeologist saved you a week of reading COBOL, a star helps other BAs find it.

## License

[MIT](LICENSE) © 2026 yashkkapilesh

The HTML report and share card embed two fonts under the SIL Open Font License 1.1:
Schibsted Grotesk and JetBrains Mono. Their licences ship next to the font files in
[src/rules_archaeologist/assets/fonts/](src/rules_archaeologist/assets/fonts/). The bundled
legacy bank sample is fictional.
