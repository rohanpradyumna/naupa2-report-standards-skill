# naupa2-report-standards

[![skills.sh](https://skills.sh/b/rohanpradyumna/naupa2-report-standards-skill)](https://skills.sh/rohanpradyumna/naupa2-report-standards-skill)

A Claude Code skill: reference, checker script and self-audit checklist for
generating and reviewing **NAUPA II** unclaimed-property holder report files
(the 625-byte fixed-width electronic format used to file with U.S. state
unclaimed property administrators), plus the cover-sheet package that
accompanies them.

Use it when building, editing, or reviewing code that produces NAUPA II
output, holder report PDFs, or due-diligence filing packages, when validating
a generated file, or when auditing an existing NAUPA report generator against
the real standard. It covers NAUPA II only, not NAUPA III.

## Install

```bash
npx skills add rohanpradyumna/naupa2-report-standards-skill
```

## Check a file

```bash
python3 skills/naupa2-report-standards/scripts/naupa2_check.py path/to/file.txt
```

Python 3.8+, no dependencies. The destination state is read from the file name
or given with `--state XX`. Pass `--state-codes codes.csv` to validate property
type and relationship codes against each state's accepted list. The script
never prints owner names, tax IDs or dates of birth.

## Contents

| Path | What it is |
|---|---|
| `skills/naupa2-report-standards/SKILL.md` | The skill: format rules, state rules, checklist, open points |
| `skills/naupa2-report-standards/references/record-layout.md` | Every field of TR1, TR2, TR3, TR5, TR6 and TR9: position, length, type, mandatory flag, allowed values |
| `skills/naupa2-report-standards/references/state-rules.md` | Per-state code validation, summary count modes, aggregation limits for 53 jurisdictions, cover forms |
| `skills/naupa2-report-standards/scripts/naupa2_check.py` | The file checker |
| `skills/naupa2-report-standards/scripts/state_rules.json` | State rules the checker reads |
| `skills/naupa2-report-standards/scripts/state_codes.example.csv` | Format of the per-state accepted-code list |
| `skills/naupa2-report-standards/scripts/test_naupa2_check.py` | Tests, on synthetic data |
| `reference/` | The 2019 NAUPA spec PDF and the list of sources with their verification status |

## Tests

```bash
cd skills/naupa2-report-standards/scripts && python3 -m unittest test_naupa2_check
```
