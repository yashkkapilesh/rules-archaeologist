# Changelog

## Unreleased

- Improve report navigation, keyboard focus, mobile controls, and print behavior while retaining the tool-specific visual system.

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-05

### Added
- `rules-archaeologist dig`, `demo` and `detectors` commands (Python 3.10+, standard library only).
- Language-agnostic reading of COBOL (fixed and free format, copybooks), PL/SQL, SQL, Java, C#, Python and JavaScript/TypeScript: comments set aside, string literals masked, units (paragraphs, procedures, methods, tables) named.
- Detectors: conditionals with business constants (IF / ELSIF / WHEN / if / elif), EVALUATE / CASE / switch / DECODE lookup tables, COBOL 88-level status codes shared across copybooks, SQL CHECK constraints, validation messages, dict / object / Map.of lookups, rates and fixed values.
- Plain-English templated sentences with an abbreviation vocabulary (ACCT-BAL becomes "account balance"), named constants resolved to their values, confidence scores, business domains and file:line traceability.
- Documentation check: a rule is "written down" when a nearby comment or a line of a Markdown or text file mentions its constant and a business word.
- The dig: folders as strata (oldest languages deepest), finds numbered with grid references.
- Outputs: terminal, Markdown catalogue, JSON, CSV, self-contained HTML report (strict CSP, no JavaScript, light and dark), 1200x630 SVG share card and a shields.io badge.
- CI gate `--max-undocumented N`, `--min-confidence`, `--exclude`.
- Optional BYOK LLM rewrite (Anthropic, OpenAI-compatible, Ollama) that is discarded per rule if it drops a number or quoted value; `--llm-dry-run` prints the exact payload.
- Agent Skill and a bundled legacy bank sample (COBOL, PL/SQL, SQL, Java, C#, Python).

[Unreleased]: https://github.com/yashkkapilesh/rules-archaeologist/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yashkkapilesh/rules-archaeologist/releases/tag/v0.1.0
