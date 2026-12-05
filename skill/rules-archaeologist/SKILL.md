---
name: rules-archaeologist
description: Extracts business rules from legacy code (COBOL, PL/SQL, SQL, Java, C#, Python, JavaScript) into a plain-English catalogue with file:line traceability, confidence and an undocumented flag. Use when asked to "find the business rules in this code", "document the legacy system", "what rules does this COBOL implement", "reverse-engineer business logic", "rules catalogue for modernisation", or "which rules are undocumented".
---

# rules-archaeologist: business rules from legacy code

The finds come from a deterministic CLI. Do not read the code and invent rules yourself:
run the tool, then add judgment on top.

## 1. Run the CLI (local, no API key)

```bash
pip install rules-archaeologist      # from a clone: PYTHONPATH=src python -m rules_archaeologist
rules-archaeologist dig PATH -f json -o /tmp/rules.json
rules-archaeologist dig PATH --out-dir dig-report          # HTML report, Markdown catalogue, CSV, card
rules-archaeologist demo                                   # see the output on the bundled sample
```

- Use `--exclude tests/` to skip test code and `--min-confidence medium` to drop weak finds.
- Markdown or text files inside PATH are used to decide whether a rule is written down.
- Do not pass `--llm` unless the user asks; `--llm-dry-run` shows what would be sent.

## 2. Read the results

From `/tmp/rules.json`: `finding`, `counts` (rules, undocumented, high/medium/low),
`layers[]`, `domains`, and `rules[]` with `rule`, `kind`, `domain`, `confidence`, `level`,
`documented`, `file`, `line`, `unit`, `constants`, `entries` (lookup tables) and `code`.

## 3. Write the commentary

Keep it separate from the catalogue and cite rule numbers and file:line exactly.

1. **The headline**: rules found, how many are undocumented, the richest layer.
2. **Rules to confirm with the business**: high-confidence undocumented rules with money,
   dates or eligibility in them (fees, limits, rates, cut-offs). One line each with file:line.
3. **Conflicts**: the same concept with different constants in different layers (for example
   a database CHECK and a COBOL IF that disagree).
4. **Likely noise**: low-confidence finds a human should check before they enter a backlog.
5. **Next step**: which domain to document or test first, and why.

## 4. If the CLI cannot be installed

Do it by hand with the same rules and say so: list every IF/WHEN/CASE/EVALUATE that compares a
business-named field to a constant or code, every validation message, every lookup table and
every CHECK constraint; write each as "When <field> <comparison> <value>, <action>." with
file:line; mark it undocumented unless a comment within three lines or a document mentions it.
