# State rules layered on the national NAUPA II format

Last verified: 2026-12-15. Covers 53 jurisdictions: the 50 states, DC, Puerto
Rico and the U.S. Virgin Islands. The machine-readable copy of sections 2 and 4
is `scripts/state_rules.json`; change that file and this one together.

The national spec says of its own code tables: "Individual States may require
different codes. Please contact the states you report to for current
information" (appendix, p.14). Every rule below is a case of that sentence.

## 1. Codes: validate against the destination state's list

The national tables hold 123 property type codes and 31 relationship codes.
States add, remove and replace codes, so a file can be correct for its state
while carrying codes the national tables do not have (single-letter
relationship codes, property codes numbered past the national range, extra
securities codes), and a national code can be one a state has retired.

Rule for a generator or reviewer:

1. Take the accepted property type and relationship codes for the destination
   state from the system of record, with a status per code: `ALLOW`, `WARN`
   (accepted, but report it) or `BLOCK`.
2. A code on the state's list as `ALLOW` passes. `WARN` is reported. `BLOCK`,
   or a code missing from the list, fails.
3. Only when no list exists for the state, fall back to the national tables
   and say that the result is unverified for that state.

The accepted lists are not bundled with this skill: they change during the
year and belong to the system that generates the files. Export them to the CSV
shape in `scripts/state_codes.example.csv` and pass `--state-codes`.

**Decided 2026-12-15, for relationship and property type codes alike.** A
state's code is written to the file exactly as the state publishes it:
`PROP-RELATIONSHIP-CODE`, `PADD-RELATIONSHIP-CODE` and `PROP-PROPERTY-TYPE`. It
is never mapped to a national code first. A state that publishes its own codes
expects to see them, and mapping discards information the state asked for. The
application's state relationship table and state property code subset are the
lists to validate against.

Those lists are only as good as their last comparison with the states. A file
can agree with a list and still be wrong if the list is. For every state whose
codes differ from the national tables, spot-check the list against the state's
current holder manual and record the date.

**Codes under review.** A code whose acceptance by a state is in doubt is
`WARN`, not `ALLOW` and not `BLOCK`. The file is produced, and the code is
reported on every run. `WARN` is temporary: someone owns checking the state's
manual and moving the code to `ALLOW` or `BLOCK`.

## 2. SUMM-NBR-OF-RECORDS: count mode per state

The spec contradicts itself on p.13. The field definition counts "the HOLDER,
PROPERTY, PROPADD and SUMINFO records"; the note directly under it says the
field "should contain the count of all records contained in the file,
including the SECURITIES and TANGIBLE Record Types". States did not settle on
one reading, so the count depends on the destination state.

| Mode | Formula | Jurisdictions |
|---|---|---|
| `ALL_PHYSICAL_RECORDS` | TR1 + TR2 + TR3 + TR5 + TR6 + TR9 actually written | 51: every jurisdiction except California and Florida |
| `CORE_RECORDS_ONLY` | TR1 + TR2 + TR3 + TR9. TR5 and TR6 are still written, just not counted | California, Florida |

- **Basis.** Four states resolve the count in their own words (basis
  Explicit). The state documents were read on 2026-12-15:
  - *California* and *Florida* publish the definition with the all-records
    note removed: "including the HOLDER, PROPERTY, PROPADD and SUMINFO
    records". Core records only.
  - *North Carolina* keeps the note and drops "It is the position of ACS
    Wagers that", so it reads as the state's own instruction: "The
    SUMM-NBR-OF-RECORDS field should contain the count of all records
    contained in the file, including the SECURITIES and TANGIBLE Record
    Types." All records.
  - *Texas* rewrites the definition: "including the HOLDER, PROPERTY,
    PROPADD, SECURITIES, and SUMINFO records". With no TR6 written, that is
    every record in the file.
- The other 49 jurisdictions are basis Inferred: they take the national note
  as the default. That includes **Hawaii, Kansas and Maryland**, which an
  earlier review listed as explicit. Their documents turn out to be the
  national text unchanged, with both the limited definition and the "ACS
  Wagers" note, which is the contradiction itself and not a state rule. Their
  mode does not change; only its basis does.
- No portal rejection has been reproduced for any Inferred jurisdiction.
  Silence never means "core records only". Keep the basis next to the mode
  wherever it is shown, and treat a count-mismatch rejection from a state as
  evidence to change that state's row.
- **Texas.** The Texas Electronic Reporting Specifications (July 2009) list
  the TANGIBLE record as "Not read by Texas", and its section reads in full
  "This record is not read by Texas." Do not write TR6 records for Texas. The
  property stays on its TR2 record and in every total. This is a rule about
  which records are written, not about how they are counted.
  - That specification is the newest record-level document found, and it
    survives only as a copy on a third-party forms site. The current Texas
    instructions (publication 96-478, March 2026) have no record layout and
    ask only for "a NAUPA2 formatted file", so they neither confirm nor
    contradict it.
  - The current instructions do say: "A separate electronic report must be
    filed for your Safe Deposit Box contents and safekeeping tangible
    property." Safe deposit property for Texas therefore belongs in its own
    report, which is a filing rule to build for, beyond leaving out TR6.
- **DC, Puerto Rico, U.S. Virgin Islands (decided 2026-12-15).** The 50-state
  review did not cover them. Their holder guidance was read on 2026-12-15 and
  none of the three publishes a record layout or a count rule, so they take
  the all-records default with basis Inferred, like every other silent
  jurisdiction. What each does say:
  - *DC* requires NAUPA format through its web portal and points to NAUPA for
    the specification. Safe deposit contents are pre-approved from a separate
    list before the NAUPA file is sent.
  - *Puerto Rico* takes NAUPA format by email or CD plus paper, with no
    portal. Securities are liquidated by the holder before remittance, so a
    Puerto Rico file should not normally carry TR5 records.
  - *U.S. Virgin Islands* guidance conflicts: the holder portal and a 2024
    bulletin require NAUPA II, while the November 2024 instruction booklet
    describes Excel by email or CD. Confirm the channel with the office before
    filing.
- A jurisdiction with no rule on file is never given one by guesswork: the
  checker passes its file when there are no TR5 or TR6 records (both readings
  agree), warns when the count follows one reading, and fails when it follows
  neither.
- A file with no TR5 and no TR6 records gets the same count under both modes.

Regression test for any generator: one holder, one property, one additional
owner, one securities, one tangible and one summary record. The count is 6 for
an all-records state, 4 for California or Florida, and the same population for
Texas has no TR6 record. `scripts/test_naupa2_check.py` holds these cases.

Source: a 50-state review of state-published NAUPA II instructions dated
2026-09-29; the seven state documents behind it and the DC, Puerto Rico and
U.S. Virgin Islands holder guidance, read 2026-12-15; and the spec, p.13. Documents are listed in
`reference/REFERENCES.md`.

## 3. Report types and preliminary (type A) reports

| `HOLDER-RPT-TYPE` | Meaning | Source |
|---|---|---|
| `A` | Advertising report: "no money or property is being remitted at this time". For states on a two-cycle schedule | Spec p.4 |
| `R` | Remittance report: money or property is being remitted | Spec p.5 |
| `T` | Test report: "the data should not be considered an actual report" | Spec p.5 |

- `T` is valid NAUPA II. The layout table on p.19 lists only "A or R", which is
  why it is easy to miss, but the field definition defines all three. A test
  file is not a filing: anything sent as the real report must be `A` or `R`.
- Decided 2026-12-15: test files carry `T` and are never marked `R`, because
  an `R` test file is indistinguishable from a real filing. Run the checker
  with `--production` before release so a `T` file cannot be filed. No
  published list says which state portals accept `T` uploads; record it per
  state as portals are tried. A portal refusing a `T` file says nothing about
  the file's contents.
- On a type `A` report nothing is remitted, so `PROP-AMOUNT-REMITTED` and
  `SUMM-AMOUNT-REMITTED` are zero on every record (decided 2026-12-15). A
  California type `A` file produced by a commercial reporting product carries
  zero too. The spec's formula (remitted = advertised + addition - deletion,
  p.9) has no stated exception, so the checker warns, rather than fails, when
  a type `A` record carries the formula value, and fails any other value. Not
  yet confirmed for Puerto Rico. Advertised = reported - deduction applies to
  every report type.
- On type `R` and `T` reports the remitted formula is enforced.

## 4. Aggregate reporting

### What the spec requires of an aggregate record

| Rule | Source |
|---|---|
| Owner name is the literal `AGGREGATE` and `PROP-OWNER-TYPE-CODE` is `AP` | pp. 7, 18 |
| The aggregate record is the first property record within its property type | p.6 |
| `PROP-DESCRIPTION` lists how many properties were combined, e.g. `15-AC01, 10-AC02, 45-CK01` | p.10 |
| Aggregate property type codes exist for nine families: `AC99 CK99 CT99 IN99 MI99 MS99 SC99 TR99 UT99` | Appendix, pp. 17-18 |
| "Contact the reporting state for the Aggregate amount limit" | p.7 |

The limit applies to each item that is folded in, not to the aggregate record's
total. A $1,000 aggregate record is fine in a $50 state if it combines 25
items and impossible if it combines 15. That is why the description count
matters: without it the record cannot be checked. The checker fails a record
whose amount exceeds count x limit, and warns when the description is blank
and the amount is above the limit for a single item.

### Limits by jurisdiction

The "Published" column is the text on NAUPA's Property Type - Aggregate Amount
page, read 2026-12-15. The page carries no "last updated" date and does not say
whether a bare number means "under" or "up to" that amount, so confirm with the
state before filing close to a limit.

| | Jurisdiction | Published | Per-item limit used | Notes |
|---|---|---|---:|---|
| AL | Alabama | 50 | $50 | |
| AK | Alaska | 100 | $100 | |
| AZ | Arizona | 50 | $50 | |
| AR | Arkansas | Under 50 | $50 | |
| CA | California | <25 | $25 | Owner detail required at $25 or more since 1 July 2014 |
| CO | Colorado | 25 | $25 | |
| CT | Connecticut | 50 | $50 | |
| DE | Delaware | 50 | $50 | Only where account and owner details are unknown |
| DC | District of Columbia | 50 | $50 | |
| FL | Florida | Less Than $10 | $10 | |
| GA | Georgia | 50 | $50 | |
| HI | Hawaii | 50 | $50 | |
| ID | Idaho | No Provision | none | No aggregation: report each owner |
| IL | Illinois | 5 | $5 | |
| IN | Indiana | 50 | $50 | Items under $50 each, IC 32-34-1.5-19(b) |
| IA | Iowa | 50 | $50 | |
| KS | Kansas | 100 | $100 | |
| KY | Kentucky | $50 | $50 | |
| LA | Louisiana | 10 | $10 | |
| ME | Maine | Owner unknown property under $50 | $50 | Only where the owner is unknown |
| MD | Maryland | 100 | $100 | |
| MA | Massachusetts | 100 | $100 | |
| MI | Michigan | 50 | $50 | |
| MN | Minnesota | 100 | $100 | |
| MS | Mississippi | 100 | $100 | |
| MO | Missouri | 50 | $50 | |
| MT | Montana | 50 | $50 | |
| NE | Nebraska | N/A | none | No aggregation: report each owner |
| NV | Nevada | N/A | none | No aggregation: report each owner |
| NH | New Hampshire | <50 | $50 | |
| NJ | New Jersey | 50 | $50 | Not for dividends or stored-value cards |
| NM | New Mexico | 50 | $50 | |
| NY | New York | 20 | $20 | Records containing securities cannot be aggregated |
| NC | North Carolina | < $50 | $50 | Securities cannot be aggregated, N.C.G.S. 116B-60(b1) |
| ND | North Dakota | $25 | $25 | |
| OH | Ohio | 50 | $50 | |
| OK | Oklahoma | > 50 | $50 | Printed as "> 50", which reads as a typo for under 50. Confirm with Oklahoma |
| OR | Oregon | 0, contact the state for authorization to aggregate | none | Only with the state's authorization |
| PA | Pennsylvania | 50 | $50 | |
| PR | Puerto Rico | (blank) | unknown | Nothing published: contact the state |
| RI | Rhode Island | 50 | $50 | |
| SC | South Carolina | 50 | $50 | |
| SD | South Dakota | <10 | $10 | |
| TN | Tennessee | <50 (less than 50) | $50 | |
| TX | Texas | $25 | $25 | |
| UT | Utah | 50 | $50 | |
| VT | Vermont | 25 | $25 | |
| VA | Virginia | 100 | $100 | |
| VI | U.S. Virgin Islands | (blank) | unknown | Nothing published: contact the state |
| WA | Washington | Under $5 | $5 | |
| WV | West Virginia | 3 | $3 | |
| WI | Wisconsin | 50 | $50 | |
| WY | Wyoming | 50 | $50 | |

### Block or flag (decided 2026-12-15)

A generator blocks an aggregate record where the rule is certain and flags it
where it is not. The checker's errors and warnings follow the same split.

| | Cases |
|---|---|
| Block (checker: error) | An aggregate record for Idaho, Nebraska or Nevada. Aggregated securities for New York or North Carolina. An amount above item count x the state's per-item limit |
| Flag (checker: warning) | Oregon, which needs the state's authorization. Puerto Rico and the U.S. Virgin Islands, which publish no amount. Oklahoma, whose published limit is unclear. A blank description. A code other than the family's `xx99` code. An aggregate record that is not first within its property type |

Aggregation is optional in every state: none requires it. Blocking therefore
never prevents a valid filing; it only means the owners are reported
individually.

Test data should be realistic per state. An aggregate scenario belongs only in
states that allow aggregation, carries a description that lists the combined
counts, and stays within the state's limit. One identical aggregate record
copied into every state's file will be wrong for several of them.

Source: https://unclaimed.org/property-type-aggregate-amount/ and, for New
Jersey, https://www.nj.gov/treasury/unclaimed-property/BusinessFAQs.shtml
("Properties less than $50 may be aggregated and accumulated to a single
property record for the same property type code").

## 5. Cover sheets and verification forms

NAUPA publishes no cover sheet. Whatever accompanies the file must agree with
the summary record: property count, total reported, total remitted and total
shares, including properties coded `ZZZZ`. The checker prints these figures
for each file, with a breakdown by property type, under "the cover sheet must
show", and compares them with `--cover-properties`, `--cover-reported` and
`--cover-remitted` when given.

A cover sheet should show: holder name, FEIN, contact, report year and type,
property count, total amount, total shares, the negative-report indicator and
a certification with signature.

| State | Form | Status | What was confirmed |
|---|---|---|---|
| Oklahoma | Form 496-UP, Verification and Checklist | Verified | "All holder reports must be submitted with a completed and notarized Verification of Report form." Shows holder name, address, FEIN, state and date of incorporation, a property-code checklist, totals for dollars, shares and safekeeping items, a sworn signature and a notary block |
| New York | Form AC2709, Verification and Checklist | Verified | Not sent with an uploaded report: "If you upload your report, do not mail a separate Verification and Checklist"; the portal generates it. Shows organization, FEIN, contact, an officer's certification and totals for cash, issues and shares. No notary block |
| Pennsylvania | Holder Report Cover Sheet, or form AP-1 | Partly verified | When paying by check after e-filing, "print a 'Holder Report Cover Sheet' or use the AP-1 form"; the AP-1 must be signed. The AP-1's own fields were not read |
| California | Form UFS-1 | Unverified | The form's page could not be read. Search results describe it as required with all reports and uploaded to the holder portal |
| Florida | DFS-UP-111 | Not found | No current Florida source mentions this form number or a cover sheet. Treat it as legacy until a current source turns up |
| Wisconsin, New Jersey | none | Verified | Wisconsin: "We do not require a notarized affidavit after your electronic filing". New Jersey's FAQ says reports need not be notarized |

## 6. Owner tax ID

The national spec marks `PROP-OWNER-TAXID` "R": supply it if known. No state
was found whose primary holder guidance makes the SSN or TIN mandatory for a
property type. Florida, Wisconsin, New Jersey and New York all word it as "if
known" or equivalent. One unverified lead says an SSN is required for bank
accounts and wages in Indiana or Maine; both state manuals could not be read.

Until a source exists, the rule is format only: 9 digits with no hyphens, or
blank. When a state requirement is confirmed, enforce it with
`--require-tin MS01,AC01` (named owners with those property types must carry a
tax ID).
