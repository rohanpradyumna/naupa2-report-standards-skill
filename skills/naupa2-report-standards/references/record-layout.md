# NAUPA II record layout, field by field

Last verified: 2026-12-15, against the layout tables on pp. 19-24 of the NAUPA
Standard Electronic File Format (11/20/2019 revision) and the field
definitions on pp. 4-14. The 1/29/2025 revision has the same layout.

This file is generated from the `LAYOUT` tables in `scripts/naupa2_check.py`
(`python3 scripts/naupa2_check.py --layout-md`), so the positions the checker
uses and the positions documented here cannot drift apart. Change the script,
then regenerate.

## How to read the tables

- **From / To** are 1-based byte positions within the 625-byte record.
- **Type** `N` = numeric: right-justified, zero-filled, decimal point assumed
  and never written. `C` = character: left-justified, space-filled.
- **M/R/O** `M` = mandatory, the file is rejected without it. `R` = required
  if known. `O` = optional. `M*` = mandatory only under the condition in the
  notes column.
- Implied decimals: dollar amounts 2, share quantities 4, interest rate 4.
  `$253.73` is `0000025373`; `543.73` shares is `000005437300`; `5.00%` is
  `0050000`.
- Dates are three fields, CCYY + MM + DD. Write a real calendar date or leave
  all eight bytes blank. Do not write `00000000`: the acceptable values are
  CCYY 1000-9999, MM 01-12, DD 01-31, and zeros are outside all three. The
  checker fails zeros in a required date (`PROP-ST-TRANS-DATE`,
  `TANG-OPENED-DATE`) and warns on zeros in an optional one, since some vendor
  output zero-fills optional dates and states accept it.

## Places where the published tables are wrong or unclear

| Where | What the spec prints | What to use | Why |
|---|---|---|---|
| `HOLDER-RPT-TYPE` (p.19) | "A or R" | A, R or T | The field definition on p.5 defines T as a test report |
| `PADD-OWNER-ADDRESS3` (p.22) | 174-204 | 175-204 | 174 is the last byte of ADDRESS2; the length is 30 |
| `PADD-SEQ-NUMBER` (p.22) | 290-282 | 290-292 | Length is 3 and the next field starts at 293 |
| `TANG-BOX-NUMBER`, `TANG-DESCRIPTION` (p.23) | Type N | Treat as C | They hold box identifiers and free-text descriptions |
| `HOLDER-CONTACT1-ADDR2`, `-ADDR3` (p.19) | M | Blank is normal | A one-line address has nothing to put there |
| `PROP-OWNER-TAXID` (p.21) vs `PADD-OWNER-TAXID` (p.22) | N on the property record, C "space fill" on the additional-owner record | 9 digits, or blank when unknown, on both | Zero-filling an unknown SSN creates a false identifier |
| `SUMM-NBR-OF-RECORDS` (p.13) | The definition counts HOLDER, PROPERTY, PROPADD and SUMINFO; the note beneath it counts every record | The destination state's count mode | See `state-rules.md` |
| Relationship code `UG` definition (p.16) | Says the custodian "should be coded as CU" | `CF` (Custodian) | `CU` is not in the relationship table |

## TR1 HOLDER

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "1" |
| `HOLDER-TAXID` | 2 | 10 | 9 | N | M | FEIN, 9 digits, no hyphens |
| `HOLDER-TAXID-EXT` | 11 | 14 | 4 | N | R | FEIN suffix; "0001" when the holder files one report |
| `HOLDER-RPT-YEAR` | 15 | 18 | 4 | C | M | CCYY |
| `HOLDER-RPT-TYPE` | 19 | 19 | 1 | C | M | A advertising, R remittance, T test (p.5; the p.19 table lists only A or R) |
| `HOLDER-RPT-NUMBER` | 20 | 21 | 2 | C | M | 01-99 |
| `HOLDER-RPT-FORMAT` | 22 | 22 | 1 | C | M | "R" |
| `HOLDER-SIC-CODE` | 23 | 26 | 4 | N | R | 0111-9999 |
| `HOLDER-INCORPORATED-STATE` | 27 | 28 | 2 | C | R | US postal abbreviation |
| `HOLDER-INC-DATE-CCYY` | 29 | 32 | 4 | N | R | 1000-9999 |
| `HOLDER-INC-DATE-MM` | 33 | 34 | 2 | N | R | 01-12 |
| `HOLDER-INC-DATE-DD` | 35 | 36 | 2 | N | R | 01-31 |
| `HOLDER-NAME` | 37 | 76 | 40 | C | M | A-Z / 0-9 / space / &; "The" goes last |
| `HOLDER-CITY` | 77 | 106 | 30 | C | R | A-Z / 0-9 / space |
| `HOLDER-COUNTY` | 107 | 126 | 20 | C | R | A-Z |
| `HOLDER-STATE` | 127 | 128 | 2 | C | R | US postal abbreviation |
| `HOLDER-CONTACT1-NAME` | 129 | 168 | 40 | C | M | Report contact: first middle last |
| `HOLDER-CONTACT1-ADDR1` | 169 | 198 | 30 | C | M |  |
| `HOLDER-CONTACT1-ADDR2` | 199 | 228 | 30 | C | M* | Spec table says M; blank is normal when the address has one line |
| `HOLDER-CONTACT1-ADDR3` | 229 | 258 | 30 | C | M* | Spec table says M; blank is normal |
| `HOLDER-CONTACT1-CITY` | 259 | 288 | 30 | C | M | A-Z / 0-9 / space |
| `HOLDER-CONTACT1-STATE` | 289 | 290 | 2 | C | M | US postal abbreviation |
| `HOLDER-CONTACT1-ZIP` | 291 | 299 | 9 | C | M | 5 digits + 4 spaces, or 9 digits; no hyphen, no zero padding |
| `HOLDER-CONTACT1-COUNTRY` | 300 | 302 | 3 | C | M | 3-letter ISO code, e.g. USA |
| `HOLDER-CONTACT1-TEL-AC` | 303 | 305 | 3 | N | M |  |
| `HOLDER-CONTACT1-TEL-NBR` | 306 | 312 | 7 | N | M |  |
| `HOLDER-CONTACT1-TEL-EXTENSION` | 313 | 316 | 4 | C | O | Space fill, never zero fill |
| `HOLDER-CONTACT1-EMAIL` | 317 | 366 | 50 | C | O |  |
| `HOLDER-CONTACT2-NAME` | 367 | 406 | 40 | C | O | Claims contact |
| `HOLDER-CONTACT2-ADDR1` | 407 | 436 | 30 | C | O |  |
| `HOLDER-CONTACT2-ADDR2` | 437 | 466 | 30 | C | O |  |
| `HOLDER-CONTACT2-ADDR3` | 467 | 496 | 30 | C | O |  |
| `HOLDER-CONTACT2-CITY` | 497 | 526 | 30 | C | O | A-Z / 0-9 / space |
| `HOLDER-CONTACT2-STATE` | 527 | 528 | 2 | C | O |  |
| `HOLDER-CONTACT2-ZIP` | 529 | 537 | 9 | C | O | As contact 1 |
| `HOLDER-CONTACT2-COUNTRY` | 538 | 540 | 3 | C | O |  |
| `HOLDER-CONTACT2-TEL-AC` | 541 | 543 | 3 | N | O |  |
| `HOLDER-CONTACT2-TEL-NBR` | 544 | 550 | 7 | N | O |  |
| `HOLDER-CONTACT2-TEL-EXTENSION` | 551 | 554 | 4 | C | O | Space fill |
| `HOLDER-CONTACT2-EMAIL` | 555 | 604 | 50 | C | O |  |
| `HOLDER-FAX-AC` | 605 | 607 | 3 | N | O |  |
| `HOLDER-FAX-NBR` | 608 | 614 | 7 | N | O |  |
| `HOLDER-NAICS-CODE` | 615 | 620 | 6 | C | R |  |
| `FILLER` | 621 | 625 | 5 | C | M | Spaces |

## TR2 PROPERTY

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "2" |
| `PROP-SEQUENCE-NUMBER` | 2 | 7 | 6 | N | M | 000001 upward, +1 per property |
| `PROP-OWNER-TYPE` | 8 | 8 | 1 | C | M | "P" |
| `PROP-NAME-ID` | 9 | 9 | 1 | C | M* | "C" for a business, space for an individual |
| `PROP-OWNER-NAME-LAST` | 10 | 49 | 40 | C | M | A-Z / 0-9 / space / &; AGGREGATE / UNKNOWN where applicable |
| `PROP-OWNER-NAME-FIRST` | 50 | 79 | 30 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-NAME-MIDDLE` | 80 | 89 | 10 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-NAME-PREFIX` | 90 | 99 | 10 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-NAME-SUFFIX` | 100 | 109 | 10 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-NAME-TITLE` | 110 | 115 | 6 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-ADDRESS1` | 116 | 145 | 30 | C | R | A-Z / 0-9 / space / &; blank if unknown, never UNKNOWN |
| `PROP-OWNER-ADDRESS2` | 146 | 175 | 30 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-ADDRESS3` | 176 | 205 | 30 | C | R | A-Z / 0-9 / space / & |
| `PROP-OWNER-CITY` | 206 | 235 | 30 | C | R | A-Z / 0-9 / space; blank if unknown |
| `PROP-OWNER-COUNTY` | 236 | 255 | 20 | C | O |  |
| `PROP-OWNER-STATE` | 256 | 257 | 2 | C | R | US postal abbreviation; blank outside the US |
| `PROP-OWNER-ZIP` | 258 | 266 | 9 | C | R | 5 digits + 4 spaces, or 9 digits; no hyphen |
| `PROP-OWNER-COUNTRY` | 267 | 269 | 3 | C | R | 3-letter ISO code |
| `PROP-OWNER-TAXID` | 270 | 278 | 9 | N | R | SSN / FEIN, 9 digits, no hyphens; blank if unknown |
| `PROP-OWNER-TAXID-EXT` | 279 | 280 | 2 | C | O |  |
| `PROP-OWNER-DOB-CCYY` | 281 | 284 | 4 | N | O | 1000-9999 |
| `PROP-OWNER-DOB-MM` | 285 | 286 | 2 | N | O | 01-12 |
| `PROP-OWNER-DOB-DD` | 287 | 288 | 2 | N | O | 01-31 |
| `PROP-ST-TRANS-DATE-CCYY` | 289 | 292 | 4 | N | R | Last activity date; "This field is required" (p.8) |
| `PROP-ST-TRANS-DATE-MM` | 293 | 294 | 2 | N | R | 01-12; "01" when only the year is known |
| `PROP-ST-TRANS-DATE-DD` | 295 | 296 | 2 | N | R | 01-31; "01" when the day is unknown |
| `PROP-EN-TRANS-DATE-CCYY` | 297 | 300 | 4 | N | O | Periodic payments only |
| `PROP-EN-TRANS-DATE-MM` | 301 | 302 | 2 | N | O | 01-12 |
| `PROP-EN-TRANS-DATE-DD` | 303 | 304 | 2 | N | O | 01-31 |
| `PROP-PROPERTY-TYPE` | 305 | 308 | 4 | C | R | 4-character property type code accepted by the state |
| `PROP-AMOUNT-REPORTED` | 309 | 318 | 10 | N | M | 2 decimals assumed |
| `PROP-DEDUCTION-TYPE` | 319 | 320 | 2 | C | M* | Mandatory if deduction amount > 0: DW IW MC SW TW ZZ |
| `PROP-DEDUCTION-AMOUNT` | 321 | 330 | 10 | N | M | 2 decimals; never negative |
| `PROP-AMOUNT-ADVERTISED` | 331 | 340 | 10 | N | M | Reported - deduction |
| `PROP-ADDITION-TYPE` | 341 | 342 | 2 | C | R | If addition amount or shares > 0: DR DV IN ME SP ZZ |
| `PROP-ADDITION-AMOUNT` | 343 | 352 | 10 | N | M | 2 decimals |
| `PROP-DELETION-TYPE` | 353 | 354 | 2 | C | R | If deletion amount or shares > 0: ER RO RS ZZ |
| `PROP-DELETION-AMOUNT` | 355 | 364 | 10 | N | M | 2 decimals; never negative |
| `PROP-AMOUNT-REMITTED` | 365 | 374 | 10 | N | M | Advertised + addition - deletion (cash) |
| `PROP-INTEREST-FLAG` | 375 | 375 | 1 | C | M* | Y if interest bearing, otherwise N |
| `PROP-INTEREST-RATE` | 376 | 382 | 7 | N | R | 4 decimals: 5.00% = 0050000; required when flag = Y |
| `PROP-STOCK-ISSUE-NAME` | 383 | 407 | 25 | C | R | If security |
| `PROP-STOCK-CUSIP` | 408 | 416 | 9 | C | R | If security |
| `PROP-NUMBER-OF-SHARES` | 417 | 428 | 12 | N | R | 4 decimals: 543.73 = 000005437300 |
| `PROP-ADD-SHARES` | 429 | 440 | 12 | N | R | 4 decimals |
| `PROP-DEL-SHARES` | 441 | 452 | 12 | N | R | 4 decimals |
| `PROP-REM-SHARES` | 453 | 464 | 12 | N | R | 4 decimals |
| `PROP-UNEXCHANGED-ISSUE-NAME` | 465 | 489 | 25 | C | R | If unexchanged |
| `PROP-UNEXCHANGED-CUSIP` | 490 | 498 | 9 | C | R | If unexchanged |
| `PROP-UNEXCHANGED-SHARES` | 499 | 510 | 12 | N | R | 4 decimals |
| `PROP-ACCT-NUMBER` | 511 | 530 | 20 | C | O | Policy / account / box number |
| `PROP-CHECK-NUMBER` | 531 | 550 | 20 | C | O |  |
| `PROP-DESCRIPTION` | 551 | 600 | 50 | C | O | Aggregate records list combined counts, e.g. 15-AC01, 10-AC02 |
| `PROP-RELATIONSHIP-CODE` | 601 | 602 | 2 | C | M | Relationship code accepted by the state |
| `PROP-OWNER-TYPE-CODE` | 603 | 604 | 2 | C | M | AP aggregate, OT named owner, UN unknown owner |
| `FILLER` | 605 | 625 | 21 | C | M | Spaces |

## TR3 PROPADD

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "3" |
| `PADD-SEQUENCE-NUMBER` | 2 | 7 | 6 | N | M | PROP-SEQUENCE-NUMBER of the property it belongs to |
| `PADD-OWNER-TYPE` | 8 | 8 | 1 | C | M | "A" |
| `PADD-OWNER-NAME-LAST` | 9 | 48 | 40 | C | M | A-Z / 0-9 / space / & |
| `PADD-OWNER-NAME-FIRST` | 49 | 78 | 30 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-NAME-MIDDLE` | 79 | 88 | 10 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-NAME-PREFIX` | 89 | 98 | 10 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-NAME-SUFFIX` | 99 | 108 | 10 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-NAME-TITLE` | 109 | 114 | 6 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-ADDRESS1` | 115 | 144 | 30 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-ADDRESS2` | 145 | 174 | 30 | C | R | A-Z / 0-9 / space / & |
| `PADD-OWNER-ADDRESS3` | 175 | 204 | 30 | C | R | A-Z / 0-9 / space / & (spec table misprints "174-204") |
| `PADD-OWNER-CITY` | 205 | 234 | 30 | C | R | A-Z / 0-9 / space |
| `PADD-OWNER-COUNTY` | 235 | 254 | 20 | C | O |  |
| `PADD-OWNER-STATE` | 255 | 256 | 2 | C | R | Blank outside the US |
| `PADD-OWNER-ZIP` | 257 | 265 | 9 | C | R | 5 digits + 4 spaces, or 9 digits; no hyphen |
| `PADD-OWNER-COUNTRY` | 266 | 268 | 3 | C | R | 3-letter ISO code |
| `PADD-OWNER-TAXID` | 269 | 277 | 9 | C | R | 9 digits, no hyphens; space fill if unknown |
| `PADD-OWNER-TAXID-EXT` | 278 | 279 | 2 | C | R | Space fill |
| `PADD-OWNER-DOB-CCYY` | 280 | 283 | 4 | N | O | 1000-9999 |
| `PADD-OWNER-DOB-MM` | 284 | 285 | 2 | N | O | 01-12 |
| `PADD-OWNER-DOB-DD` | 286 | 287 | 2 | N | O | 01-31 |
| `PADD-RELATIONSHIP-CODE` | 288 | 289 | 2 | C | M | Relationship code accepted by the state |
| `PADD-SEQ-NUMBER` | 290 | 292 | 3 | N | M | 001 upward per property (spec table misprints "290-282") |
| `PADD-OWNER-TYPE-CODE` | 293 | 294 | 2 | C | M | AP / OT / UN |
| `PADD-NAME-ID` | 295 | 295 | 1 | C | M* | "C" or space |
| `FILLER` | 296 | 625 | 330 | C | M | Spaces |

## TR5 SECURITIES

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "5" |
| `PROP-SEQUENCE-NUMBER` | 2 | 7 | 6 | N | M | PROP-SEQUENCE-NUMBER of the property it belongs to |
| `SECR-SUBISSUE-NAME` | 8 | 157 | 150 | C | O |  |
| `SECR-ORIGINAL-SHRS-HELD` | 158 | 169 | 12 | N | O | 4 decimals |
| `SECR-ORIGINAL-REG-NAME` | 170 | 239 | 70 | C | O | Exact registration name |
| `SECR-DELIVERY-METHOD` | 240 | 249 | 10 | C | M | ACCOUNT, DTC, PHYSICAL or UNT |
| `SECR-CERTIFICATE` | 250 | 269 | 20 | C | O | Original certificate number |
| `SECR-SYMBOL` | 270 | 279 | 10 | C | O |  |
| `SECR-DEPOSIT-ACCOUNT` | 280 | 299 | 20 | C | O |  |
| `SECR-MUTL-FAMILY` | 300 | 349 | 50 | C | O |  |
| `FILLER` | 350 | 625 | 276 | C | M | Spaces |

## TR6 TANGIBLE

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "6" |
| `PROP-SEQUENCE-NUMBER` | 2 | 7 | 6 | N | M | PROP-SEQUENCE-NUMBER of the property it belongs to |
| `TANG-SEQUENCE-NUMBER` | 8 | 10 | 3 | N | M | 001 upward per property |
| `TANG-BOX-NUMBER` | 11 | 35 | 25 | C | M | Spec table types it "N"; it holds box / receipt identifiers, so it is checked as text |
| `TANG-DESCRIPTION` | 36 | 160 | 125 | C | M | Spec table types it "N"; checked as text |
| `TANG-UNPAID-RENT` | 161 | 172 | 12 | N | O | 2 decimals |
| `TANG-DRILLING-FEES` | 173 | 184 | 12 | N | O | 2 decimals |
| `TANG-OPENED-DATE-CCYY` | 185 | 188 | 4 | N | M |  |
| `TANG-OPENED-DATE-MM` | 189 | 190 | 2 | N | M |  |
| `TANG-OPENED-DATE-DD` | 191 | 192 | 2 | N | M |  |
| `TANG-OPENED-BY` | 193 | 217 | 25 | C | O |  |
| `TANG-EXPIRED-DATE-CCYY` | 218 | 221 | 4 | N | O |  |
| `TANG-EXPIRED-DATE-MM` | 222 | 223 | 2 | N | O |  |
| `TANG-EXPIRED-DATE-DD` | 224 | 225 | 2 | N | O |  |
| `TANG-CATEGORY-TYPE-CODE` | 226 | 229 | 4 | C | R | State-defined; contact each state |
| `FILLER` | 230 | 625 | 396 | C | M | Spaces |

## TR9 SUMINFO

| Field | From | To | Len | Type | M/R/O | Allowed values and notes |
|---|---:|---:|---:|:-:|:-:|---|
| `TR-CODE` | 1 | 1 | 1 | N | M | "9" |
| `SUMM-NBR-OF-RECORDS` | 2 | 7 | 6 | N | M | Record count under the destination state's count mode |
| `SUMM-NBR-OF-PROPERTIES` | 8 | 13 | 6 | N | M | Number of TR2 records |
| `SUMM-AMOUNT-REPORTED` | 14 | 25 | 12 | N | M | 2 decimals; sum of PROP-AMOUNT-REPORTED |
| `SUMM-DEDUCTION-AMOUNT` | 26 | 37 | 12 | N | M | 2 decimals |
| `SUMM-AMOUNT-ADVERTISED` | 38 | 49 | 12 | N | M | 2 decimals |
| `SUMM-ADDITION-AMOUNT` | 50 | 61 | 12 | N | M | 2 decimals |
| `SUMM-DELETION-AMOUNT` | 62 | 73 | 12 | N | M | 2 decimals |
| `SUMM-AMOUNT-REMITTED` | 74 | 85 | 12 | N | M | 2 decimals |
| `SUMM-NBR-OF-SHARES` | 86 | 99 | 14 | N | M | 4 decimals; sum of PROP-NUMBER-OF-SHARES |
| `SUMM-SHARES-ADD` | 100 | 113 | 14 | N | M | 4 decimals |
| `SUMM-SHARES-DEL` | 114 | 127 | 14 | N | M | 4 decimals |
| `SUMM-SHARES-REMITTED` | 128 | 141 | 14 | N | M | 4 decimals |
| `SUMM-NEGATIVE-REPORT` | 142 | 142 | 1 | C | O | Y or space; Y means the file is TR1 + TR9 only |
| `SUMM-SOFTWARE-VERSION` | 143 | 162 | 20 | C | M |  |
| `SUMM-CREATOR` | 163 | 182 | 20 | C | M |  |
| `SUMM-CREATOR-CONTACT` | 183 | 252 | 70 | C | M |  |
| `FILLER` | 253 | 625 | 373 | C | M | Spaces |

