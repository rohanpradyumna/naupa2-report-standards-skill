# References

Sources behind `skills/naupa2-report-standards/`. Last reviewed 2026-12-15.

Status words used below:

- **Read**: the page or document was opened and the cited statement was found
  in it on the date shown.
- **Unverified**: the source exists but its content could not be read, or it
  was not re-read in this review.
- **Not found**: no current source supports the statement.

## Bundled in this repository

- **`NAUPA-Standard-Electronic-File-Format-2019.pdf`**: the official NAUPA
  Standard Electronic File Format, 11/20/2019 revision, from
  [unclaimed.org](https://unclaimed.org/wp-content/uploads/NAUPAStandardElectronicFileFormat-11.20.19.pdf).
  Primary source for the record layout, field rules and national code tables.
  **Read** in full, 2026-12-15.

## National sources

| Source | Used for | Status |
|---|---|---|
| [NAUPA II Standard, 1/29/2025 revision](https://unclaimed.org/wp-content/uploads/NAUPAIIStandardElectronicFileFormat-1.29.25.pdf) | Confirms the 2019 text is current | **Read** 2026-12-15. Compared with the 2019 revision as extracted text: the only differences are the country-code reference (now the ISO site) and the NAICS link. Not bundled |
| [NAUPA: Property Type - Aggregate Amount](https://unclaimed.org/property-type-aggregate-amount/) | Aggregation limits for every jurisdiction | **Read** 2026-12-15. The page has no "last updated" date. Puerto Rico and the U.S. Virgin Islands are blank; Oklahoma is printed as "> 50" |
| [NAST: SURCH](https://nast.org/urrp) | Retirement clearinghouse scope | **Unverified**: reachable when first cited, not re-read |
| [NAUPA III information](https://unclaimed.org/naupa3/) | NAUPA III codes appearing in NAUPA II files | **Unverified**: not re-read |

## State sources: submission and reciprocity

| Source | Used for | Status |
|---|---|---|
| [Wisconsin DOR Publication 82](https://www.revenue.wi.gov/DOR%20Publications/pb82.pdf) | Reciprocal reporting | **Read** 2026-12-15, section 3.C.(4): Wisconsin has reciprocal agreements with most states; California property goes to California |
| [New York OSC: electronic reporting](https://www.osc.ny.gov/unclaimed-funds/reporters/electronic-reporting) and the [reporting handbook](https://www.osc.ny.gov/files/unclaimed-funds/reporters/pdf/complete-report-handbook.pdf) | Upload or manual online entry | **Read** 2026-12-15. Excel and NYCD formats are no longer accepted; NAUPA II is the only file format accepted as of 2025. An earlier version of the skill said magnetic tape and email were rejected: neither page says that, and the statement was removed |
| [Ohio Division of Unclaimed Funds: reporting webinar, 9/28/2026](https://dam.assets.ohio.gov/image/upload/com.ohio.gov/UNFD/Webinars-Videos/ReportingWebinar_9.28.2026.pdf) | Fully electronic reporting | **Read** 2026-12-15. The portal page itself (unclaimedfunds.ohio.gov) renders only a title to a text reader |
| [Texas Comptroller: unclaimed property](https://comptroller.texas.gov/programs/unclaimed/) | Online filing | **Read** 2026-12-15: "Reports are filed online." 34 TAC 13.21(a) requires NAUPA format filed electronically |
| [Kentucky State Treasury: report unclaimed property](https://treasury.ky.gov/unclaimedproperty/Pages/Report-Unclaimed-Property.aspx) | Dedicated portal | **Read** 2026-12-15: "All reports must be filed using this portal." |
| [Delaware: submit a report](https://unclaimedproperty.delaware.gov/app/submit-a-report) | Online portal | **Unverified**: the page needs JavaScript and could not be read. NAUPA's Delaware page lists it as the reporting site |
| California State Controller holder reporting portal | Online portal | **Unverified**: not re-read |

## State sources: summary record count

From a 50-state review of `SUMM-NBR-OF-RECORDS` dated 2026-09-29. All seven
documents were **read** on 2026-12-15. Three classifications changed.

| State | Finding | Document |
|---|---|---|
| California | Core records only. The definition lists HOLDER, PROPERTY, PROPADD and SUMINFO and the all-records note is absent | ["Standard NAUPA II Instructions", July 2010](https://www.zillionforms.com/2009/P4140137.PDF), a third-party copy. The State Controller's June 2011 version, read from the Internet Archive, has the same wording. sco.ca.gov refused the request, so no current copy was read |
| Florida | Core records only. Same as California: no all-records note | ["NAUPA Standard Format", Florida Department of Financial Services, dated 2022-04-13](https://claimyourcashfl.gov/wp-content/uploads/2026/09/NAUPA-Standard-Format.pdf). The older fltreasurehunt.gov address redirects |
| North Carolina | All records, stated as the state's own rule: the note is kept and the "ACS Wagers" attribution removed | [Electronic File Format Requirements](https://www.nccash.com/documents/forms-and-guides/nc-electronic-file-format-requirements/download), a file created 2026-10-09 |
| Texas | Count lists HOLDER, PROPERTY, PROPADD, SECURITIES and SUMINFO. TANGIBLE is "Not read by Texas" | ["Electronic Reporting Specifications 2009", July 2009](https://www.zillionforms.com/2009/P4149136.PDF), a third-party copy. The current [Reporting Instructions, pub. 96-478, March 2026](https://claimittexas.gov/docs/96-478.pdf) have no record layout; they require a separate electronic report for safe deposit contents |
| Hawaii | **Changed:** national text unchanged, with both the limited definition and the note. Not a state rule | [NAUPA Standard Electronic File Format, file dated 2025-11-28](https://budget.hawaii.gov/wp-content/uploads/2020/02/NAUPAStandardElectronicFileFormat.2025.11.28.pdf) |
| Kansas | **Changed:** national text unchanged | [File dated 2019-03-11](https://kansascash.ks.gov/assets/files/naupa_format_revised.pdf) |
| Maryland | **Changed:** national text unchanged | The recorded address now returns 404. Read from the [Internet Archive snapshot of 2025-06-06](https://web.archive.org/web/20250606213137/https://www.marylandcomptroller.gov/content/dam/mdcomp/md/unclaimed-property/NaupaStandard.pdf). No current state-hosted copy was found |

Hawaii, Kansas and Maryland still count all records, because the national
default applies to them. What changed is the basis, from Explicit to Inferred.

Still wanted: a current, state-hosted record-level specification for
California and for Texas.

DC, Puerto Rico and the U.S. Virgin Islands were not in that review. Their
holder guidance was **read** on 2026-12-15; none publishes a record layout or a
count rule.

| Jurisdiction | What was read | What it says |
|---|---|---|
| District of Columbia | [Instruction booklet, rev. 07/27/21](https://cfo.dc.gov/sites/default/files/dc/sites/ocfo/publication/attachments/Unclaimed%20Property%20Instruction%20Booklet_rev%20072721.pdf) and the holder portal text | NAUPA format through the web portal; refers to NAUPA for the specification. Safe deposit contents are pre-approved from a separate list first |
| Puerto Rico | [OCIF inactive accounts page](https://ocif.pr.gov/en/cuentasinactivas), the holder guide and the Act 36 reporting forms | NAUPA format by email or CD, plus paper; no portal. Securities are liquidated by the holder before remittance. Two older documents had no readable text |
| U.S. Virgin Islands | [Holder portal](https://usviholder.unclaimedproperty.com/), Bulletin 2024-02 and the [instruction booklet of 11/4/2024](https://ltg.gov.vi/wp-content/uploads/2024/11/Revised-VI-Unclaimed-Property-Instruction-Booklet-11-4-2024.pdf) | The portal and bulletin require NAUPA II; the later booklet describes Excel by email or CD. The guidance conflicts |

What the DC and U.S. Virgin Islands upload validators enforce sits behind a
login and was not read.

## State sources: aggregation, forms, tax ID

| Source | Used for | Status |
|---|---|---|
| [New Jersey Treasury: business FAQs](https://www.nj.gov/treasury/unclaimed-property/BusinessFAQs.shtml) | $50 aggregation | **Read** 2026-12-15 |
| [Oklahoma Form 496-UP](https://www.oklahoma.gov/content/dam/ok/en/treasurer/documents/unclaimed-property/holder-information/Notarized-Verification_Checklist.pdf) and the [holder information page](https://oklahoma.gov/treasurer/unclaimed-property/holder-information.html) | Notarized verification with every report | **Read** 2026-12-15 |
| [New York Form AC2709](https://www.osc.ny.gov/files/unclaimed-funds/reporters/pdf/ac2709.pdf) | Verification and Checklist | **Read** 2026-12-15: not mailed when the report is uploaded |
| [Pennsylvania holder reporting book](https://www.patreasury.gov/pdf/unclaimed-property/Holder-Reporting-Book.pdf) | Cover sheet or AP-1 with a check payment | **Read** 2026-12-15. The AP-1 form itself was not read |
| [California Form UFS-1](https://www.sco.ca.gov/Files-UPD/form_rptg_ufs-1.pdf) | Required report form | **Unverified**: the file could not be read |
| Florida form DFS-UP-111 | Cover sheet | **Not found** in current Florida sources, including the [reporting instructions manual](https://www.myfloridacfo.com/appresources/UPMIS/HolderReporting/Reporting-Instructions-Manual.pdf). Probably legacy |
| States that make the owner SSN or TIN mandatory | Tax ID rule | **Not found**. Florida, Wisconsin, New Jersey and New York word it as "if known". Indiana and Maine manuals could not be read |

## Other sources

| Source | Used for | Status |
|---|---|---|
| [Tennessee NAUPA property type codes chart](https://treasury.tn.gov/Portals/0/Documents/Unclaimed%20Property/Reporting/Holder%20Reporting%20Charts/NAUPAPropertyTypeCodes_UCPHolderBook.pdf) | A state not accepting virtual-currency codes | **Read** 2026-12-15 ("Updated June 2026"). It has no virtual-currency codes, but it is not purely the classic set: it adds CS, HS and IR codes plus SD80 and SD81. The skill text was corrected |
| [Eisen: How to Create a NAUPA File](https://www.witheisen.com/post/how-to-create-a-naupa-file) | Common mistakes | **Read** 2026-12-15 |
| [UPPO: Identify and eliminate common reporting errors](https://www.uppo.org/blogpost/925381/227558/Identify-and-eliminate-common-reporting-errors) | Rejection reasons | **Unverified**: the title is indexed but the page refused the request |

## Not bundled, by design

Per-state accepted code lists (property type and relationship codes with
ALLOW, WARN or BLOCK status) come from the system that generates the files and
change during the year. Pass an export to the checker with `--state-codes`.

## Keeping this current

When a section of the skill is re-verified, update its "Last verified" date in
`SKILL.md` section 11 and the status and date here. When a state changes a
rule, change `scripts/state_rules.json`, `references/state-rules.md` and this
file together, and run the tests.
