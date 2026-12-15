---
name: naupa2-report-standards
description: Reference, checker script and self-audit checklist for NAUPA II unclaimed-property holder report files (625-byte fixed-width electronic format) and the cover-sheet package that accompanies them. Covers the field-by-field record layout, per-state rules (accepted codes, summary record count, aggregation limits, report types) and a one-command file checker. Use whenever building, editing, or reviewing code that produces NAUPA II output, holder report PDFs, or due-diligence filing packages, when validating a generated NAUPA II file, or when asked to judge an existing NAUPA report generator against the real standard.
---

# NAUPA II Report Generation Standard

Compiled from the official NAUPA (National Association of Unclaimed Property
Administrators, unclaimed.org) specification, state-published instructions and
NAUPA's own state tables. Page numbers refer to the 11/20/2019 revision of the
spec, which is bundled with this repository. Each section ends with its source
and the date it was last verified; section 11 lists what has been decided
and what is still unconfirmed.

**Scope: NAUPA II only.** NAUPA III is a different format and is not covered.

## Where things are

| Need | Go to |
|---|---|
| Check a generated file | `scripts/naupa2_check.py` (section 9) |
| Position, length, type and allowed values of any field | `references/record-layout.md` |
| A state's count mode, aggregation limit, cover form, code rules | `references/state-rules.md` |
| Machine-readable state rules | `scripts/state_rules.json` |
| What has been decided and what is still open | Section 11 |

## 1. What NAUPA II is

A **625-byte fixed-width record format**. The first byte of every record is
`TR-CODE`; the other 624 bytes hold that record type's fields.

| TR-CODE | Record | Purpose |
|---|---|---|
| 1 | HOLDER | One per report: the reporting company |
| 2 | PROPERTY | One per property and primary owner |
| 3 | PROPADD | An additional owner; carries the property's sequence number |
| 4, 7, 8 | *(reserved)* | Not used |
| 5 | SECURITIES | Optional detail after a PROPERTY record (delivery method, registration); at most one per property |
| 6 | TANGIBLE | Optional detail after a PROPERTY record (safe-deposit contents); one or more per property |
| 9 | SUMINFO | One per report, last record: totals for balancing |

File-wide rules:

- Numeric (`N`) fields are **right-justified and zero-filled**, with the
  decimal point assumed and never written (`$253.73` is `0000025373`). This
  includes the share fields.
- Character (`C`) fields are **left-justified and space-filled**.
- Records are separated by **CR LF**. The file is plain ASCII with no control
  characters.
- Property sequence numbers start at `000001` and rise by 1. TR3, TR5 and TR6
  records follow their property record and repeat its sequence number.
- A file may hold several Holder Reports (HOLDER to SUMINFO blocks, one after
  another). That is for several holder entities reporting to **one state**. It
  is never a way to combine states.

`HOLDER-RPT-TYPE` (byte 19) has three values: `A` advertising report (nothing
is remitted yet; two-cycle states), `R` remittance report, `T` test report.
`T` is defined on p.5 even though the layout table on p.19 lists only "A or R".
A test file is not a filing.

Source: spec pp. 2-6, 19. Last verified 2026-12-15. The 2019 and 1/29/2025
revisions were compared as text: they differ only in the country-code and NAICS
reference links.

## 2. Name fields: the rule that is easy to get wrong

Every name field (`HOLDER-NAME`, `PROP-OWNER-NAME-LAST/FIRST/MIDDLE/PREFIX/SUFFIX/TITLE`,
`PADD-OWNER-NAME-*`) has the same acceptable values:

> **(V) = A-Z / 0-9 / Space / &**

No periods, hyphens, apostrophes or commas, and no lower case.

- **Punctuation is never allowed.** Spec: "Punctuation should never be used
  under any circumstances (periods, commas, apostrophes, etc.)"
- **"The" moves to the end**: "The Smith Company" becomes "Smith Company The".
  The same holds when "The" sits behind a leading word such as `DBA`, and
  "The" is never written to the PREFIX field: a name parser that treats it as
  a title leaves `SMITH COMPANY` in LAST, which is wrong.
- **Do not abbreviate the first word**: "American" not "Amer", "National" not
  "Natl", "first" never "1st", unless the number is part of a registered name
  ("A1 Inc", "84 Lumber").
- **Space out initials**: "J J Reynolds", not "JJ Reynolds".
- **Individuals are split** across LAST, FIRST and MIDDLE. A whole name packed
  into LAST, or a one-word name with no first name, is either a business
  (`PROP-NAME-ID` = `C`) or a data problem.
- **Aggregate records** carry the owner name `AGGREGATE`; unknown owners carry
  `UNKNOWN`.

A sanitizer that strips most punctuation but lets periods, hyphens or dashes
through is non-compliant. The allowed set is exactly `A-Z0-9 &`.

Source: spec pp. 5, 7, 10 and the (V) column on pp. 19-22. Last verified
2026-12-15.

## 3. Other field formats

| Field kind | Rule | Common failure |
|---|---|---|
| Dates (CCYY, MM, DD) | A real calendar date, or all eight bytes blank. Write blanks, not `00000000`, when there is no date: zeros in a required date fail, zeros in an optional date are reported as a warning because some vendor output does this and states accept it. `PROP-ST-TRANS-DATE` is required; use `01` for an unknown month or day | Zero-filled empty dates; 30 February |
| ZIP (9 bytes) | 5 digits + 4 spaces, or 9 digits. No hyphen. Never pad a 5-digit ZIP with zeros | `44601-493`: hyphen kept and the last digit cut off |
| State | US postal abbreviation; blank when the address is outside the US | Province codes with a blank country |
| Country | 3-letter ISO 3166-1 code (`USA`, `CAN`) | 2-letter codes |
| Owner tax ID (9 bytes) | 9 digits with no hyphens, or blank when unknown | Zero-filled or placeholder SSNs |
| Amounts | 10 digits on the property record and 12 on the summary, 2 decimals assumed, never negative | Space fill |
| Shares | 12 digits on the property record and 14 on the summary, 4 decimals assumed | Space fill; 2 decimals instead of 4 |
| Interest rate | 7 digits, 4 decimals assumed (`5.00%` is `0050000`); required when the flag is `Y` | |
| Address, city | Blank when unknown. Never the word `UNKNOWN` | `ADDRESS UNKNOWN` |
| Telephone extension | Space fill, never zero fill | |

Money on every property record: **advertised = reported - deduction** and, on
`R` and `T` reports, **remitted = advertised + addition - deletion**. On a
type `A` report **remitted is zero**, on every property and in the summary. A
deduction, addition or deletion type code is required whenever its amount (or
its share count) is above zero. The summary record repeats the six amount
totals and four share totals, and each must equal the sum of the property
records.

All positions, lengths and mandatory flags are in `references/record-layout.md`,
with a list of the places where the spec's own tables are misprinted.

Source: spec pp. 5-14, 19-24. Last verified 2026-12-15.

## 4. Filing convention: one file per state

- The several-reports-in-one-file mechanism is scoped to **one destination
  state**.
- **Reciprocity** exists but is narrow and state-specific. Wisconsin, for
  example, has agreements with most states for incidental amounts but requires
  California property to go to California. It is not a substitute for filing
  per state.
- **SURCH** (States' Unclaimed Retirement Clearing House) is a real
  one-filing-for-many-states clearinghouse, but only for uncashed
  retirement-plan distribution checks of $1,000 or less.
- **A general holder file never mixes states.** Group properties by effective
  state and write one file and one cover sheet per state.

Submission is through each state's own portal: New York (NAUPA file upload or
manual online entry; NAUPA II is the only file format accepted as of 2025),
Ohio (fully electronic; paper and fax are not accepted), Texas ("Reports are
filed online"), Kentucky ("All reports must be filed using this portal"),
Delaware and California. There is no shared multi-state upload.

Source: spec p.4; Wisconsin DOR Pub. 82; nast.org/urrp; state portal pages in
`reference/REFERENCES.md`. Last verified 2026-12-15, except Delaware (page could
not be read), California and SURCH (not re-read).

## 5. State rules on top of the national format

The spec says of its own tables: "Individual States may require different
codes" (p.14). Four things differ by state. Details and the full tables are in
`references/state-rules.md`.

**Codes.** Validate every property type and relationship code against the
*destination state's* accepted list (`ALLOW`, `WARN`, `BLOCK`), not only the
national tables. A state code that is not in the national tables is not an
error; a code the state does not accept is. Without a state list, a
non-national code is "unverified", never silently passed.

**Summary record count.** `SUMM-NBR-OF-RECORDS` counts every record for 51
jurisdictions and only TR1 + TR2 + TR3 + TR9 for **California and Florida**.
Four states say so in their own words (California, Florida, North Carolina,
Texas); the other 49 take the national note as the default, and that basis is
recorded as Inferred. **Texas** does not read TR6, so no TR6 records are
written for Texas, and it asks for safe deposit contents in a separate report.

**Report type.** On a type `A` report nothing is remitted, so remitted amounts
are zero. `T` marks a test file.

**Aggregation.** Each state sets its own per-item limit, from $3 (West
Virginia) to $100. Idaho, Nebraska and Nevada have no aggregation; Oregon
needs authorization; New York and North Carolina exclude securities; Puerto
Rico and the U.S. Virgin Islands publish nothing. The limit applies to each
item folded in, so the description's item count (`15-AC01, 10-AC02`) is what
makes an aggregate record checkable. The aggregate record comes first within
its property type and normally uses the family's `xx99` code.

Source: see `references/state-rules.md`. Last verified 2026-12-15.

## 6. National code tables

- **Relationship codes (31)**: AD, AG, AF, AN, BF, CP, CN, CF, DF, ES, EX, FB,
  GR, HE, IN, JT, JS, TC, JE, OR, OT, PD, PA, PO, RE, SO, TE, UG, UT, UN, UF
  (effective 09/26/2013).
- **Owner type codes**: `AP` aggregate property, `OT` all owners except
  aggregate or unknown, `UN` unknown owner.
- **Deduction**: DW, IW, MC, SW, TW, ZZ. **Addition**: DR, DV, IN, ME, SP, ZZ.
  **Deletion**: ER, RO, RS, ZZ.
- **Security delivery**: ACCOUNT, DTC, PHYSICAL, UNT.
- **Property type codes (123)**: AC01-08, CK01-16, CS01-04, CT01-05, HS01-03,
  IN01-08, IR01-10, MI01-09, MS01-18, SC01-20, SD01-03, TR01-05, UT01-04, the
  nine aggregate codes AC99 CK99 CT99 IN99 MI99 MS99 SC99 TR99 UT99, and ZZZZ.

These are the national defaults only. Section 5 governs what a given state
accepts.

**NAUPA III codes leaking into NAUPA II.** Some states already accept codes
from NAUPA III drafts in NAUPA II files, such as `VC01`/`VC02` (virtual
currency). Others do not: Tennessee's chart (updated June 2026) adds CS, HS
and IR codes plus SD80 and SD81 to the classic set but has no virtual-currency
codes. Never emit such a code without confirming the destination state
accepts it.

Source: spec appendix, pp. 14-18. Last verified 2026-12-15.

## 7. Cover sheet

NAUPA publishes no cover sheet template. The package that goes with a file
shows holder name, FEIN, contact, report year and type, property count, total
amount, total shares, the negative-report indicator and a certification with
signature.

- Every count and total on the cover sheet **equals the summary record**,
  including properties coded `ZZZZ`.
- Some states require their own form. Oklahoma requires the notarized Form
  496-UP with every report. New York generates its Verification and Checklist
  (AC2709) on upload, so none is mailed. Pennsylvania asks for its Holder
  Report Cover Sheet or form AP-1 with a check payment. California's UFS-1 and
  Florida's DFS-UP-111 are unverified. See `references/state-rules.md`,
  section 5.

Source: state forms listed in `reference/REFERENCES.md`. Last verified
2026-12-15.

## 8. Common rejection reasons

- A missing mandatory (`M`) field: files are returned whole, not partly
  accepted.
- Numeric fields not zero-filled, character fields not left-justified.
- A summary count or total that does not balance under the state's rule.
- Property type or relationship codes the state does not accept.
- ZIP+4 written with a hyphen or cut short; zero-filled dates.
- State rules beyond the shared format, such as a required verification form.
- Due-diligence letters sent outside the window before the report due date.

Source: UPPO "Identify and eliminate common reporting errors" (title confirmed,
content not readable), Eisen "How to Create a NAUPA File", and the checks in
section 9. Last verified 2026-12-15.

## 9. The checker

```bash
python3 scripts/naupa2_check.py FILE [FILE ...]
```

Python 3.8+, standard library only. Exit status 0 means no errors, 1 means at
least one error, 2 means it could not run. It never prints owner names, tax IDs
or dates of birth.

| Option | Use |
|---|---|
| `--state XX` | Destination state. Default: the two-letter state in the file name |
| `--state-codes codes.csv` | Accepted codes per state (`state,code_type,code,status[,note]`); format in `scripts/state_codes.example.csv` |
| `--production` | Fail on report type `T` |
| `--require-tin MS01,AC01` | Named owners with these property types must carry a tax ID |
| `--cover-properties N --cover-reported D --cover-remitted D` | Compare the cover sheet's figures with the summary record |
| `--strict` | Exit 1 on warnings too |
| `--json` | Machine-readable output |
| `--layout-md` | Print the record layout tables |

What it checks: ASCII and control characters; 625-byte records and CR LF;
record order and sequence numbers; every field's type, justification, fill and
mandatory flag; name, address, date, ZIP, state, country and tax ID formats;
report type; "The" placement and name shape; amount and share arithmetic;
adjustment codes; interest flag; property type, relationship, owner type and
delivery codes (against the state list when given); aggregate records against
the spec and the state's limit; record types the state does not read; summary
totals; the summary count under the state's mode; the negative-report flag;
cover sheet figures. It also prints the figures the cover sheet must show.

Each check reports `PASS`, `WARN`, `FAIL` or `SKIP`. A `WARN` means "a person
should look", for instance a code that could not be verified because no state
list was given, or an aggregate record with a blank description.

Run `python3 -m unittest test_naupa2_check` in `scripts/` after changing the
script or `state_rules.json`.

## 10. Self-audit checklist

When building or reviewing a NAUPA II generator, check each of these. The
checker covers the ones marked (c).

- [ ] **One file and one cover sheet per effective state.**
- [ ] (c) Every record is 625 bytes, ends with CR LF, and is plain ASCII.
- [ ] (c) One HOLDER first and one SUMINFO last per report; TR3, TR5 and TR6
      follow their property; sequence numbers are unique and in order.
- [ ] (c) Name fields hold only `A-Z 0-9 space &`; "The X" is written "X The".
- [ ] (c) Numeric fields are zero-filled and right-justified, including share
      fields; character fields are space-filled and left-justified; every field
      is at its exact width.
- [ ] (c) Dates are valid or blank, and required dates are present; ZIP, state,
      country and tax ID follow section 3.
- [ ] (c) Mandatory fields are populated unless the spec's own condition says
      otherwise (a deduction type only when the deduction amount is above zero).
- [ ] (c) Advertised = reported - deduction on every record; remitted =
      advertised + addition - deletion on `R` reports; remitted is zero on `A`.
- [ ] (c) `HOLDER-RPT-TYPE` is `A` or `R` on anything filed; `T` only on test
      files.
- [ ] (c) Every property type and relationship code is on the **destination
      state's** accepted list; `WARN` codes are reported; NAUPA III codes are
      flagged, not assumed accepted.
- [ ] (c) `SUMM-NBR-OF-RECORDS` follows the state's count mode; summary amounts
      and shares equal the property records.
- [ ] (c) No TR6 records in a Texas file.
- [ ] (c) Aggregate (`AP`) records only where the state allows aggregation and
      within its per-item limit; first within their property type; description
      lists the combined counts.
- [ ] The count mode's basis (Explicit or Inferred) is stored and shown, and a
      jurisdiction with no mode on file is blocked rather than given a guess.
- [ ] The cover sheet's counts and totals equal the summary record, including
      `ZZZZ` properties, and the state's own form is used where one is
      required.
- [ ] Due-diligence letters went out inside the state's window.

## 11. Decisions, open points and verification status

### Decided

Decided by the skill's owner on the dates shown. Rows 1 to 6 are the six points
raised in the validation review of December 2026.

| # | Point | Decision | Decided |
|---|---|---|---|
| 1 | Relationship codes per state | State codes are written to `PROP-RELATIONSHIP-CODE` and `PADD-RELATIONSHIP-CODE` exactly as the state publishes them, never mapped to a national code. The application's state relationship table is the list to validate against. That table should be spot-checked against the state's own holder manual for each state whose codes differ from the national 31 | 2026-12-15 |

| 2 | Property codes per state | Same rule as point 1: property type codes are written as the state publishes them and validated against the application's state property code subset, which gets the same spot-check. A code marked "review pending" is `WARN`: the file is produced and the code is reported on every run until someone checks the state's manual and sets it to `ALLOW` or `BLOCK`. `WARN` is a temporary status with an owner, not a resting place | 2026-12-15 |

| 3 | Report type `T` | Test files carry `T`. Anything filed is `A` or `R`, and the release check runs the checker with `--production`, which fails a `T` file. A test file is never marked `R`: it would be indistinguishable from a real filing. No published list says which state portals accept `T` uploads, so record that per state as portals are tried; a portal refusing a `T` file says nothing about the file's contents | 2026-12-15 |

| 4 | Remitted on type `A` | Remitted is zero on a type `A` report, on every property record and in the summary (spec p.4: nothing is remitted yet). A California type `A` file produced by a commercial reporting product carries zero as well. Because the formula on p.9 has no stated exception, the checker warns rather than fails when a type `A` record carries advertised + addition - deletion, and fails any other value. Not yet confirmed for Puerto Rico | 2026-12-15 |

| 6 | Aggregation | The generator blocks where the rule is certain and flags where it is not. **Block:** an aggregate record for Idaho, Nebraska or Nevada; aggregated securities for New York or North Carolina; an amount above item count x the state's per-item limit. **Flag:** Oregon (needs the state's authorization), Puerto Rico and the U.S. Virgin Islands (nothing published), Oklahoma (published limit unclear), a blank description, a non-`xx99` code. Aggregation is optional in every state, so blocking never prevents a valid filing. Test data must be realistic per state: no aggregate record where aggregation is not allowed, a description that lists the combined counts, an amount within the limit | 2026-12-15 |

| 5 | Summary count for DC, PR and VI | All three count every record, basis Inferred. Their holder guidance was read and none publishes a record layout or a count rule, so they are treated like every other silent jurisdiction. They no longer need to be blocked for want of a mode | 2026-12-15 |

### Still open or ambiguous

Nothing below is settled. Each row says what the skill does meanwhile and who
can close it.

| Item | Why it is open | What the skill does now | Who can close it |
|---|---|---|---|
| Per-state code lists | Not bundled, and not yet compared with each state's own manual | Validates against a list passed with `--state-codes`; otherwise warns on any non-national code | Team: supply the export, then spot-check the states whose codes differ |
| Codes marked "review pending" | Acceptance by the state is in doubt | Reports them as `WARN` on every run | Whoever owns each code: check the state's manual, set `ALLOW` or `BLOCK` |
| Count mode for 49 jurisdictions | Inferred from the national note; no state confirmation and no portal rejection reproduced | Counts all records and labels the basis Inferred | A portal test or a rejection per state |
| California count rule | Confirmed from 2010 and 2011 documents only; the State Controller's site could not be read | Core records only | Anyone who can open the current California specification |
| Texas tangible records | The "not read by Texas" rule comes from a July 2009 specification; no current record-level one exists. Tried on synthetic data only | Fails a Texas file that carries TR6 | Team: a real file with a safe deposit property; ask Texas whether the rule still holds |
| Texas safe deposit report | Current Texas instructions ask for a separate electronic report for safe deposit contents | Documented, not checked | Team: decide how that report is produced |
| Remitted on type `A` for Puerto Rico | Zero is confirmed for California only | Passes zero, warns on the formula value | A Puerto Rico filing or the Puerto Rico office |
| Which portals accept `T` files | No published list | Accepts `T`; `--production` rejects it | Recorded per state as portals are tried |
| U.S. Virgin Islands filing channel | The portal and a 2024 bulletin require NAUPA II; the later instruction booklet describes Excel | Treated as a NAUPA II jurisdiction | The Virgin Islands office |
| What the DC and Virgin Islands upload validators enforce | Behind a login | Not known | Anyone with a holder account |
| Aggregate limit: Oklahoma | Published as "> 50", which reads as a typo | Uses $50 and warns | Oklahoma |
| Aggregate limit: Puerto Rico, U.S. Virgin Islands | Nothing published | Warns on any aggregate record | The two offices |
| Aggregate limits generally | NAUPA's table does not say whether a bare number means "under" or "up to", and carries no date | Fails only when the amount exceeds item count x limit | Each state, before filing near a limit |
| Oregon aggregation | Needs the state's authorization, which a file cannot show | Warns | Whoever holds the authorization |
| Owner tax ID | No state was found that makes it mandatory; an unverified lead points to Indiana or Maine for bank accounts and wages | Checks format only; `--require-tin` enforces it once known | Anyone who can read the Indiana and Maine manuals |
| State cover forms | California UFS-1 unread, Pennsylvania AP-1 fields unread, no current source for Florida DFS-UP-111 | Documented as unverified | Research, or the states |
| Remitted shares | The spec gives no formula for shares; number + added - deleted is inferred by analogy with cash | Warns, never fails | Team, or a state's rejection |
| Space-filled optional numeric fields | The spec says numeric fields are zero-filled but vendors differ on unused ones (interest rate, original shares held) | Warns | Team: pick one and keep to it |
| Address characters | The spec's acceptable values exclude `#`, `/`, `-` and `.` in address lines; states commonly accept them | Warns | A state's rejection |
| Name shape | "Single-word name" and "full name in LAST" are heuristics, not spec rules | Warns | Reviewer judgment per record |

### Verification status

| Section | Last verified | Checked against | QA files reviewed against it |
|---|---|---|---|
| 1-3, 6 and `references/record-layout.md` | 2026-12-15 | 2019 spec, read in full; 2025 revision compared as text | Files from the QA runs of 10 and 11 December 2026 |
| 4 | 2026-12-15 | Wisconsin Pub. 82 and the NY, OH, TX and KY pages read; DE, CA and SURCH not | Not covered by the review |
| 5: codes | 2026-12-15 | Spec p.14; no state lists bundled | Files from the QA runs of 10 and 11 December 2026 |
| 5: summary count | 2026-12-15 | The CA, FL, HI, KS, MD, NC and TX documents and the DC, PR and VI guidance, all read. No current Texas record-level specification exists | Files from the QA runs of 10 and 11 December 2026 |
| 5: aggregation | 2026-12-15 | NAUPA aggregate amount page, read in full | Files from the QA runs of 10 and 11 December 2026 |
| 7 | 2026-12-15 | State forms: 2 verified, 1 partly, 2 unverified | Files from the QA runs of 10 and 11 December 2026 |
| 8 | 2026-12-15 | 1 of 2 articles readable | Not covered by the review |

The last column names the QA runs whose generated files were reviewed against
that section in the validation review of December 2026; it records what was
compared, not that every file passed. Update the date and this column whenever
a section is re-verified against a later run.
`reference/REFERENCES.md` lists every source with its URL and whether it was
read.
