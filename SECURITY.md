# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| < 0.1 | No |

## Reporting a vulnerability

Please report vulnerabilities privately via GitHub: **Security > Report a vulnerability** on this repository (private vulnerability reporting). Do not open a public issue.

You can expect an acknowledgement within 3 business days and a status update within 10 business days. Confirmed issues are fixed in a patch release and credited in the changelog unless you prefer otherwise.

## Scope

In scope: the `rules-archaeologist` CLI and library, generated outputs (HTML, SVG, Markdown, JSON, CSV) and the Agent Skill.

Examples: script injection in generated HTML/SVG, Markdown injection, CSV formula injection, any network call without `--llm`, API keys written to disk or logs, crashes or runaway resource use on crafted source files.

Out of scope: vulnerabilities in LLM providers, and disagreements about whether something is a business rule (please open a normal issue).

## Threat model (local-first)

- Source files are treated as **untrusted** and only read, never executed: 2 MiB per file, 5,000 files and 200 MiB per run; binary files, symlinks, hidden folders and vendor/build folders are skipped; no `eval`, `exec`, pickle, YAML or shell.
- All code-derived text is escaped in HTML, SVG and Markdown; CSV cells that start with `=`, `+`, `-` or `@` are prefixed so spreadsheets do not run them. The HTML report carries a strict Content-Security-Policy (`default-src 'none'`), contains no JavaScript and loads nothing remote.
- No network access unless `--llm` is passed. Then: HTTPS only (plain HTTP only to a localhost Ollama), a 60 s timeout, keys only from environment variables and never printed.
- The LLM receives only each rule's templated sentence and its code excerpt (at most 400 characters). Rewrites that drop a number or quoted value are rejected; counts, confidence and documentation status never change.
