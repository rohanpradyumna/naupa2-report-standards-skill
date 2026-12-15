#!/usr/bin/env python3
"""Check NAUPA II holder report files (625-byte fixed-width records).

    python3 naupa2_check.py FILE [FILE ...] [--state XX] [--state-codes codes.csv]

Standard library only, Python 3.8+. Exit status: 0 = no errors, 1 = at least
one error, 2 = the command could not run.

The record layout below is transcribed from the NAUPA Standard Electronic File
Format (11/20/2019 revision, layout tables on pp. 19-24). State rules (summary
record count mode, suppressed record types, aggregation limits) are read from
state_rules.json next to this script. Per-state accepted code lists are not
bundled: export them from the system of record and pass --state-codes.

Owner names, tax IDs and dates of birth are never echoed in the output.
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys
from collections import Counter, OrderedDict

RECLEN = 625
VALID_TR = "123569"
RECORD_NAMES = OrderedDict([
    ("1", "HOLDER"), ("2", "PROPERTY"), ("3", "PROPADD"),
    ("5", "SECURITIES"), ("6", "TANGIBLE"), ("9", "SUMINFO"),
])

# ---------------------------------------------------------------------------
# Record layout: (field, first byte, last byte, type, M/R/O, kind, note)
#   type  N = numeric (right-justified, zero-filled), C = character
#   M/R/O mandatory / required if known / optional; "M*" = mandatory only
#         under the condition in the note (checked by a dedicated rule)
#   kind  how the field is validated (see check_field)
# ---------------------------------------------------------------------------
NAME_V = "A-Z / 0-9 / space / &"

HOLDER = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"1"'),
    ("HOLDER-TAXID", 2, 10, "N", "M", "num", "FEIN, 9 digits, no hyphens"),
    ("HOLDER-TAXID-EXT", 11, 14, "N", "R", "num_blankwarn", 'FEIN suffix; "0001" when the holder files one report'),
    ("HOLDER-RPT-YEAR", 15, 18, "C", "M", "year", "CCYY"),
    ("HOLDER-RPT-TYPE", 19, 19, "C", "M", "code", "A advertising, R remittance, T test (p.5; the p.19 table lists only A or R)"),
    ("HOLDER-RPT-NUMBER", 20, 21, "C", "M", "code", "01-99"),
    ("HOLDER-RPT-FORMAT", 22, 22, "C", "M", "code", '"R"'),
    ("HOLDER-SIC-CODE", 23, 26, "N", "R", "num_blank", "0111-9999"),
    ("HOLDER-INCORPORATED-STATE", 27, 28, "C", "R", "state", "US postal abbreviation"),
    ("HOLDER-INC-DATE-CCYY", 29, 32, "N", "R", "datepart", "1000-9999"),
    ("HOLDER-INC-DATE-MM", 33, 34, "N", "R", "datepart", "01-12"),
    ("HOLDER-INC-DATE-DD", 35, 36, "N", "R", "datepart", "01-31"),
    ("HOLDER-NAME", 37, 76, "C", "M", "name", NAME_V + '; "The" goes last'),
    ("HOLDER-CITY", 77, 106, "C", "R", "city", "A-Z / 0-9 / space"),
    ("HOLDER-COUNTY", 107, 126, "C", "R", "county", "A-Z"),
    ("HOLDER-STATE", 127, 128, "C", "R", "state", "US postal abbreviation"),
    ("HOLDER-CONTACT1-NAME", 129, 168, "C", "M", "text", "Report contact: first middle last"),
    ("HOLDER-CONTACT1-ADDR1", 169, 198, "C", "M", "text", ""),
    ("HOLDER-CONTACT1-ADDR2", 199, 228, "C", "M*", "text", "Spec table says M; blank is normal when the address has one line"),
    ("HOLDER-CONTACT1-ADDR3", 229, 258, "C", "M*", "text", "Spec table says M; blank is normal"),
    ("HOLDER-CONTACT1-CITY", 259, 288, "C", "M", "city", "A-Z / 0-9 / space"),
    ("HOLDER-CONTACT1-STATE", 289, 290, "C", "M", "state", "US postal abbreviation"),
    ("HOLDER-CONTACT1-ZIP", 291, 299, "C", "M", "zip", "5 digits + 4 spaces, or 9 digits; no hyphen, no zero padding"),
    ("HOLDER-CONTACT1-COUNTRY", 300, 302, "C", "M", "country", "3-letter ISO code, e.g. USA"),
    ("HOLDER-CONTACT1-TEL-AC", 303, 305, "N", "M", "num", ""),
    ("HOLDER-CONTACT1-TEL-NBR", 306, 312, "N", "M", "num", ""),
    ("HOLDER-CONTACT1-TEL-EXTENSION", 313, 316, "C", "O", "text", "Space fill, never zero fill"),
    ("HOLDER-CONTACT1-EMAIL", 317, 366, "C", "O", "email", ""),
    ("HOLDER-CONTACT2-NAME", 367, 406, "C", "O", "text", "Claims contact"),
    ("HOLDER-CONTACT2-ADDR1", 407, 436, "C", "O", "text", ""),
    ("HOLDER-CONTACT2-ADDR2", 437, 466, "C", "O", "text", ""),
    ("HOLDER-CONTACT2-ADDR3", 467, 496, "C", "O", "text", ""),
    ("HOLDER-CONTACT2-CITY", 497, 526, "C", "O", "city", "A-Z / 0-9 / space"),
    ("HOLDER-CONTACT2-STATE", 527, 528, "C", "O", "state", ""),
    ("HOLDER-CONTACT2-ZIP", 529, 537, "C", "O", "zip", "As contact 1"),
    ("HOLDER-CONTACT2-COUNTRY", 538, 540, "C", "O", "country", ""),
    ("HOLDER-CONTACT2-TEL-AC", 541, 543, "N", "O", "num_blank", ""),
    ("HOLDER-CONTACT2-TEL-NBR", 544, 550, "N", "O", "num_blank", ""),
    ("HOLDER-CONTACT2-TEL-EXTENSION", 551, 554, "C", "O", "text", "Space fill"),
    ("HOLDER-CONTACT2-EMAIL", 555, 604, "C", "O", "email", ""),
    ("HOLDER-FAX-AC", 605, 607, "N", "O", "num_blank", ""),
    ("HOLDER-FAX-NBR", 608, 614, "N", "O", "num_blank", ""),
    ("HOLDER-NAICS-CODE", 615, 620, "C", "R", "text", ""),
    ("FILLER", 621, 625, "C", "M", "filler", "Spaces"),
]

PROPERTY = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"2"'),
    ("PROP-SEQUENCE-NUMBER", 2, 7, "N", "M", "num", "000001 upward, +1 per property"),
    ("PROP-OWNER-TYPE", 8, 8, "C", "M", "code", '"P"'),
    ("PROP-NAME-ID", 9, 9, "C", "M*", "code", '"C" for a business, space for an individual'),
    ("PROP-OWNER-NAME-LAST", 10, 49, "C", "M", "name", NAME_V + "; AGGREGATE / UNKNOWN where applicable"),
    ("PROP-OWNER-NAME-FIRST", 50, 79, "C", "R", "name", NAME_V),
    ("PROP-OWNER-NAME-MIDDLE", 80, 89, "C", "R", "name", NAME_V),
    ("PROP-OWNER-NAME-PREFIX", 90, 99, "C", "R", "name", NAME_V),
    ("PROP-OWNER-NAME-SUFFIX", 100, 109, "C", "R", "name", NAME_V),
    ("PROP-OWNER-NAME-TITLE", 110, 115, "C", "R", "name", NAME_V),
    ("PROP-OWNER-ADDRESS1", 116, 145, "C", "R", "addr", NAME_V + "; blank if unknown, never UNKNOWN"),
    ("PROP-OWNER-ADDRESS2", 146, 175, "C", "R", "addr", NAME_V),
    ("PROP-OWNER-ADDRESS3", 176, 205, "C", "R", "addr", NAME_V),
    ("PROP-OWNER-CITY", 206, 235, "C", "R", "city", "A-Z / 0-9 / space; blank if unknown"),
    ("PROP-OWNER-COUNTY", 236, 255, "C", "O", "text", ""),
    ("PROP-OWNER-STATE", 256, 257, "C", "R", "state", "US postal abbreviation; blank outside the US"),
    ("PROP-OWNER-ZIP", 258, 266, "C", "R", "zip", "5 digits + 4 spaces, or 9 digits; no hyphen"),
    ("PROP-OWNER-COUNTRY", 267, 269, "C", "R", "country", "3-letter ISO code"),
    ("PROP-OWNER-TAXID", 270, 278, "N", "R", "tin", "SSN / FEIN, 9 digits, no hyphens; blank if unknown"),
    ("PROP-OWNER-TAXID-EXT", 279, 280, "C", "O", "text", ""),
    ("PROP-OWNER-DOB-CCYY", 281, 284, "N", "O", "datepart", "1000-9999"),
    ("PROP-OWNER-DOB-MM", 285, 286, "N", "O", "datepart", "01-12"),
    ("PROP-OWNER-DOB-DD", 287, 288, "N", "O", "datepart", "01-31"),
    ("PROP-ST-TRANS-DATE-CCYY", 289, 292, "N", "R", "datepart", 'Last activity date; "This field is required" (p.8)'),
    ("PROP-ST-TRANS-DATE-MM", 293, 294, "N", "R", "datepart", '01-12; "01" when only the year is known'),
    ("PROP-ST-TRANS-DATE-DD", 295, 296, "N", "R", "datepart", '01-31; "01" when the day is unknown'),
    ("PROP-EN-TRANS-DATE-CCYY", 297, 300, "N", "O", "datepart", "Periodic payments only"),
    ("PROP-EN-TRANS-DATE-MM", 301, 302, "N", "O", "datepart", "01-12"),
    ("PROP-EN-TRANS-DATE-DD", 303, 304, "N", "O", "datepart", "01-31"),
    ("PROP-PROPERTY-TYPE", 305, 308, "C", "R", "code", "4-character property type code accepted by the state"),
    ("PROP-AMOUNT-REPORTED", 309, 318, "N", "M", "num", "2 decimals assumed"),
    ("PROP-DEDUCTION-TYPE", 319, 320, "C", "M*", "code", "Mandatory if deduction amount > 0: DW IW MC SW TW ZZ"),
    ("PROP-DEDUCTION-AMOUNT", 321, 330, "N", "M", "num", "2 decimals; never negative"),
    ("PROP-AMOUNT-ADVERTISED", 331, 340, "N", "M", "num", "Reported - deduction"),
    ("PROP-ADDITION-TYPE", 341, 342, "C", "R", "code", "If addition amount or shares > 0: DR DV IN ME SP ZZ"),
    ("PROP-ADDITION-AMOUNT", 343, 352, "N", "M", "num", "2 decimals"),
    ("PROP-DELETION-TYPE", 353, 354, "C", "R", "code", "If deletion amount or shares > 0: ER RO RS ZZ"),
    ("PROP-DELETION-AMOUNT", 355, 364, "N", "M", "num", "2 decimals; never negative"),
    ("PROP-AMOUNT-REMITTED", 365, 374, "N", "M", "num", "Advertised + addition - deletion (cash)"),
    ("PROP-INTEREST-FLAG", 375, 375, "C", "M*", "code", "Y if interest bearing, otherwise N"),
    ("PROP-INTEREST-RATE", 376, 382, "N", "R", "num_blankwarn", "4 decimals: 5.00% = 0050000; required when flag = Y"),
    ("PROP-STOCK-ISSUE-NAME", 383, 407, "C", "R", "text", "If security"),
    ("PROP-STOCK-CUSIP", 408, 416, "C", "R", "text", "If security"),
    ("PROP-NUMBER-OF-SHARES", 417, 428, "N", "R", "num", "4 decimals: 543.73 = 000005437300"),
    ("PROP-ADD-SHARES", 429, 440, "N", "R", "num", "4 decimals"),
    ("PROP-DEL-SHARES", 441, 452, "N", "R", "num", "4 decimals"),
    ("PROP-REM-SHARES", 453, 464, "N", "R", "num", "4 decimals"),
    ("PROP-UNEXCHANGED-ISSUE-NAME", 465, 489, "C", "R", "text", "If unexchanged"),
    ("PROP-UNEXCHANGED-CUSIP", 490, 498, "C", "R", "text", "If unexchanged"),
    ("PROP-UNEXCHANGED-SHARES", 499, 510, "N", "R", "num", "4 decimals"),
    ("PROP-ACCT-NUMBER", 511, 530, "C", "O", "text", "Policy / account / box number"),
    ("PROP-CHECK-NUMBER", 531, 550, "C", "O", "text", ""),
    ("PROP-DESCRIPTION", 551, 600, "C", "O", "text", "Aggregate records list combined counts, e.g. 15-AC01, 10-AC02"),
    ("PROP-RELATIONSHIP-CODE", 601, 602, "C", "M", "code", "Relationship code accepted by the state"),
    ("PROP-OWNER-TYPE-CODE", 603, 604, "C", "M", "code", "AP aggregate, OT named owner, UN unknown owner"),
    ("FILLER", 605, 625, "C", "M", "filler", "Spaces"),
]

PROPADD = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"3"'),
    ("PADD-SEQUENCE-NUMBER", 2, 7, "N", "M", "num", "PROP-SEQUENCE-NUMBER of the property it belongs to"),
    ("PADD-OWNER-TYPE", 8, 8, "C", "M", "code", '"A"'),
    ("PADD-OWNER-NAME-LAST", 9, 48, "C", "M", "name", NAME_V),
    ("PADD-OWNER-NAME-FIRST", 49, 78, "C", "R", "name", NAME_V),
    ("PADD-OWNER-NAME-MIDDLE", 79, 88, "C", "R", "name", NAME_V),
    ("PADD-OWNER-NAME-PREFIX", 89, 98, "C", "R", "name", NAME_V),
    ("PADD-OWNER-NAME-SUFFIX", 99, 108, "C", "R", "name", NAME_V),
    ("PADD-OWNER-NAME-TITLE", 109, 114, "C", "R", "name", NAME_V),
    ("PADD-OWNER-ADDRESS1", 115, 144, "C", "R", "addr", NAME_V),
    ("PADD-OWNER-ADDRESS2", 145, 174, "C", "R", "addr", NAME_V),
    ("PADD-OWNER-ADDRESS3", 175, 204, "C", "R", "addr", NAME_V + ' (spec table misprints "174-204")'),
    ("PADD-OWNER-CITY", 205, 234, "C", "R", "city", "A-Z / 0-9 / space"),
    ("PADD-OWNER-COUNTY", 235, 254, "C", "O", "text", ""),
    ("PADD-OWNER-STATE", 255, 256, "C", "R", "state", "Blank outside the US"),
    ("PADD-OWNER-ZIP", 257, 265, "C", "R", "zip", "5 digits + 4 spaces, or 9 digits; no hyphen"),
    ("PADD-OWNER-COUNTRY", 266, 268, "C", "R", "country", "3-letter ISO code"),
    ("PADD-OWNER-TAXID", 269, 277, "C", "R", "tin", "9 digits, no hyphens; space fill if unknown"),
    ("PADD-OWNER-TAXID-EXT", 278, 279, "C", "R", "text", "Space fill"),
    ("PADD-OWNER-DOB-CCYY", 280, 283, "N", "O", "datepart", "1000-9999"),
    ("PADD-OWNER-DOB-MM", 284, 285, "N", "O", "datepart", "01-12"),
    ("PADD-OWNER-DOB-DD", 286, 287, "N", "O", "datepart", "01-31"),
    ("PADD-RELATIONSHIP-CODE", 288, 289, "C", "M", "code", "Relationship code accepted by the state"),
    ("PADD-SEQ-NUMBER", 290, 292, "N", "M", "num", '001 upward per property (spec table misprints "290-282")'),
    ("PADD-OWNER-TYPE-CODE", 293, 294, "C", "M", "code", "AP / OT / UN"),
    ("PADD-NAME-ID", 295, 295, "C", "M*", "code", '"C" or space'),
    ("FILLER", 296, 625, "C", "M", "filler", "Spaces"),
]

SECURITIES = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"5"'),
    ("PROP-SEQUENCE-NUMBER", 2, 7, "N", "M", "num", "PROP-SEQUENCE-NUMBER of the property it belongs to"),
    ("SECR-SUBISSUE-NAME", 8, 157, "C", "O", "text", ""),
    ("SECR-ORIGINAL-SHRS-HELD", 158, 169, "N", "O", "num_blankwarn", "4 decimals"),
    ("SECR-ORIGINAL-REG-NAME", 170, 239, "C", "O", "text", "Exact registration name"),
    ("SECR-DELIVERY-METHOD", 240, 249, "C", "M", "code", "ACCOUNT, DTC, PHYSICAL or UNT"),
    ("SECR-CERTIFICATE", 250, 269, "C", "O", "text", "Original certificate number"),
    ("SECR-SYMBOL", 270, 279, "C", "O", "text", ""),
    ("SECR-DEPOSIT-ACCOUNT", 280, 299, "C", "O", "text", ""),
    ("SECR-MUTL-FAMILY", 300, 349, "C", "O", "text", ""),
    ("FILLER", 350, 625, "C", "M", "filler", "Spaces"),
]

TANGIBLE = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"6"'),
    ("PROP-SEQUENCE-NUMBER", 2, 7, "N", "M", "num", "PROP-SEQUENCE-NUMBER of the property it belongs to"),
    ("TANG-SEQUENCE-NUMBER", 8, 10, "N", "M", "num", "001 upward per property"),
    ("TANG-BOX-NUMBER", 11, 35, "C", "M", "text", 'Spec table types it "N"; it holds box / receipt identifiers, so it is checked as text'),
    ("TANG-DESCRIPTION", 36, 160, "C", "M", "text", 'Spec table types it "N"; checked as text'),
    ("TANG-UNPAID-RENT", 161, 172, "N", "O", "num_blankwarn", "2 decimals"),
    ("TANG-DRILLING-FEES", 173, 184, "N", "O", "num_blankwarn", "2 decimals"),
    ("TANG-OPENED-DATE-CCYY", 185, 188, "N", "M", "datepart", ""),
    ("TANG-OPENED-DATE-MM", 189, 190, "N", "M", "datepart", ""),
    ("TANG-OPENED-DATE-DD", 191, 192, "N", "M", "datepart", ""),
    ("TANG-OPENED-BY", 193, 217, "C", "O", "text", ""),
    ("TANG-EXPIRED-DATE-CCYY", 218, 221, "N", "O", "datepart", ""),
    ("TANG-EXPIRED-DATE-MM", 222, 223, "N", "O", "datepart", ""),
    ("TANG-EXPIRED-DATE-DD", 224, 225, "N", "O", "datepart", ""),
    ("TANG-CATEGORY-TYPE-CODE", 226, 229, "C", "R", "text", "State-defined; contact each state"),
    ("FILLER", 230, 625, "C", "M", "filler", "Spaces"),
]

SUMINFO = [
    ("TR-CODE", 1, 1, "N", "M", "tr", '"9"'),
    ("SUMM-NBR-OF-RECORDS", 2, 7, "N", "M", "num", "Record count under the destination state's count mode"),
    ("SUMM-NBR-OF-PROPERTIES", 8, 13, "N", "M", "num", "Number of TR2 records"),
    ("SUMM-AMOUNT-REPORTED", 14, 25, "N", "M", "num", "2 decimals; sum of PROP-AMOUNT-REPORTED"),
    ("SUMM-DEDUCTION-AMOUNT", 26, 37, "N", "M", "num", "2 decimals"),
    ("SUMM-AMOUNT-ADVERTISED", 38, 49, "N", "M", "num", "2 decimals"),
    ("SUMM-ADDITION-AMOUNT", 50, 61, "N", "M", "num", "2 decimals"),
    ("SUMM-DELETION-AMOUNT", 62, 73, "N", "M", "num", "2 decimals"),
    ("SUMM-AMOUNT-REMITTED", 74, 85, "N", "M", "num", "2 decimals"),
    ("SUMM-NBR-OF-SHARES", 86, 99, "N", "M", "num", "4 decimals; sum of PROP-NUMBER-OF-SHARES"),
    ("SUMM-SHARES-ADD", 100, 113, "N", "M", "num", "4 decimals"),
    ("SUMM-SHARES-DEL", 114, 127, "N", "M", "num", "4 decimals"),
    ("SUMM-SHARES-REMITTED", 128, 141, "N", "M", "num", "4 decimals"),
    ("SUMM-NEGATIVE-REPORT", 142, 142, "C", "O", "code", "Y or space; Y means the file is TR1 + TR9 only"),
    ("SUMM-SOFTWARE-VERSION", 143, 162, "C", "M", "text", ""),
    ("SUMM-CREATOR", 163, 182, "C", "M", "text", ""),
    ("SUMM-CREATOR-CONTACT", 183, 252, "C", "M", "text", ""),
    ("FILLER", 253, 625, "C", "M", "filler", "Spaces"),
]

LAYOUT = {"1": HOLDER, "2": PROPERTY, "3": PROPADD, "5": SECURITIES, "6": TANGIBLE, "9": SUMINFO}

# (label, CCYY field name, level): M = must be present, R = see check, O = optional
DATE_GROUPS = {
    "1": [("HOLDER-INC-DATE", "HOLDER-INC-DATE-CCYY", "O")],
    "2": [("PROP-OWNER-DOB", "PROP-OWNER-DOB-CCYY", "O"),
          ("PROP-ST-TRANS-DATE", "PROP-ST-TRANS-DATE-CCYY", "R"),
          ("PROP-EN-TRANS-DATE", "PROP-EN-TRANS-DATE-CCYY", "O")],
    "3": [("PADD-OWNER-DOB", "PADD-OWNER-DOB-CCYY", "O")],
    "6": [("TANG-OPENED-DATE", "TANG-OPENED-DATE-CCYY", "M"),
          ("TANG-EXPIRED-DATE", "TANG-EXPIRED-DATE-CCYY", "O")],
}
SENSITIVE = ("TAXID", "DOB", "OWNER-NAME", "ADDRESS", "CONTACT1-NAME", "CONTACT2-NAME")

# ---------------------------------------------------------------------------
# National code tables (2019 spec appendix, pp. 14-18)
# ---------------------------------------------------------------------------
DEDUCTION_CODES = {"DW", "IW", "MC", "SW", "TW", "ZZ"}
ADDITION_CODES = {"DR", "DV", "IN", "ME", "SP", "ZZ"}
DELETION_CODES = {"ER", "RO", "RS", "ZZ"}
OWNER_TYPE_CODES = {"AP", "OT", "UN"}
DELIVERY_CODES = {"ACCOUNT", "DTC", "PHYSICAL", "UNT"}
RELATIONSHIP_CODES = set(
    "AD AG AF AN BF CP CN CF DF ES EX FB GR HE IN JT JS TC JE OR OT PD PA PO RE SO TE UG UT UN UF".split())


def _family(prefix, last, extra=()):
    return ["%s%02d" % (prefix, n) for n in range(1, last + 1)] + list(extra)


PROPERTY_TYPE_CODES = set(
    _family("AC", 8, ["AC99"]) + _family("CK", 16, ["CK99"]) + _family("CS", 4) +
    _family("CT", 5, ["CT99"]) + _family("HS", 3) + _family("IN", 8, ["IN99"]) +
    _family("IR", 10) + _family("MI", 9, ["MI99"]) + _family("MS", 18, ["MS99"]) +
    _family("SC", 20, ["SC99"]) + _family("SD", 3) + _family("TR", 5, ["TR99"]) +
    _family("UT", 4, ["UT99"]) + ["ZZZZ"])
AGGREGATE_FAMILIES = {"AC", "CK", "CT", "IN", "MI", "MS", "SC", "TR", "UT"}  # families with an xx99 code

US_STATES = set(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
    "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR VI GU AS MP AA AE AP".split())

ISO_ALPHA3 = set(
    "ABW AFG AGO AIA ALA ALB AND ARE ARG ARM ASM ATA ATF ATG AUS AUT AZE BDI BEL BEN BES BFA BGD BGR BHR "
    "BHS BIH BLM BLR BLZ BMU BOL BRA BRB BRN BTN BVT BWA CAF CAN CCK CHE CHL CHN CIV CMR COD COG COK COL "
    "COM CPV CRI CUB CUW CXR CYM CYP CZE DEU DJI DMA DNK DOM DZA ECU EGY ERI ESH ESP EST ETH FIN FJI FLK "
    "FRA FRO FSM GAB GBR GEO GGY GHA GIB GIN GLP GMB GNB GNQ GRC GRD GRL GTM GUF GUM GUY HKG HMD HND HRV "
    "HTI HUN IDN IMN IND IOT IRL IRN IRQ ISL ISR ITA JAM JEY JOR JPN KAZ KEN KGZ KHM KIR KNA KOR KWT LAO "
    "LBN LBR LBY LCA LIE LKA LSO LTU LUX LVA MAC MAF MAR MCO MDA MDG MDV MEX MHL MKD MLI MLT MMR MNE MNG "
    "MNP MOZ MRT MSR MTQ MUS MWI MYS MYT NAM NCL NER NFK NGA NIC NIU NLD NOR NPL NRU NZL OMN PAK PAN PCN "
    "PER PHL PLW PNG POL PRI PRK PRT PRY PSE PYF QAT REU ROU RUS RWA SAU SDN SEN SGP SGS SHN SJM SLB SLE "
    "SLV SMR SOM SPM SRB SSD STP SUR SVK SVN SWE SWZ SXM SYC SYR TCA TCD TGO THA TJK TKL TKM TLS TON TTO "
    "TUN TUR TUV TWN TZA UGA UKR UMI URY USA UZB VAT VCT VEN VGB VIR VNM VUT WLF WSM YEM ZAF ZMB ZWE".split())

# Leading words after which a misplaced "THE" is still a misplaced "THE"
NAME_PREFIX_WORDS = {"MR", "MRS", "MS", "MM", "DR", "REV", "HON", "ATTN", "DBA", "FBO", "CO"}

CHECKS = OrderedDict([
    ("FILE-ASCII", "Plain ASCII, no control characters"),
    ("FILE-RECLEN", "Every record is 625 bytes"),
    ("FILE-CRLF", "Records end with CR LF"),
    ("FILE-TRCODE", "TR-CODE is 1, 2, 3, 5, 6 or 9"),
    ("FILE-STRUCTURE", "HOLDER first, SUMINFO last, detail records follow their property"),
    ("SEQ-PROPERTY", "Property sequence numbers start at 000001 and rise by 1"),
    ("SEQ-CHILD", "TR3 / TR6 sequence numbers; one TR5 per property"),
    ("FMT-NUMERIC", "Numeric fields are digits, zero-filled"),
    ("FMT-CHAR", "Character fields are left-justified; filler is spaces"),
    ("FMT-MANDATORY", "Mandatory fields are populated"),
    ("FMT-NAME", "Name fields use only A-Z, 0-9, space and &"),
    ("FMT-ADDRESS", "Address and city fields use the allowed characters"),
    ("FMT-DATE", "Dates are valid CCYYMMDD or blank; required dates are present"),
    ("FMT-ZIP", "ZIP is 5 digits + 4 spaces or 9 digits"),
    ("FMT-STATE", "State fields hold US postal abbreviations"),
    ("FMT-COUNTRY", "Country fields hold 3-letter ISO codes"),
    ("FMT-TIN", "Tax IDs are 9 digits or blank"),
    ("HOLDER-FIELDS", "Holder record values (year, report number, format)"),
    ("HOLDER-RPT-TYPE", "Report type is A, R or T"),
    ("NAME-THE", '"The" is moved to the end of a name'),
    ("NAME-SHAPE", "Individual names are split across LAST / FIRST"),
    ("PROP-FIELDS", "Property record values (owner type, name id, unknown markers)"),
    ("PROP-MATH", "Advertised and remitted amounts reconcile"),
    ("PROP-ADJ-CODES", "Deduction / addition / deletion codes"),
    ("PROP-INTEREST", "Interest flag and rate"),
    ("PROP-SHARES", "Remitted shares reconcile"),
    ("CODE-PROPERTY", "Property type codes are accepted by the state"),
    ("CODE-RELATIONSHIP", "Relationship codes are accepted by the state"),
    ("CODE-OWNERTYPE", "Owner type codes are AP, OT or UN"),
    ("CODE-DELIVERY", "Securities delivery method"),
    ("AGG-RULES", "Aggregate records follow the spec and the state's limit"),
    ("STATE-SUPPRESS", "No record types the state does not read"),
    ("SUM-TOTALS", "Summary amounts and shares equal the property records"),
    ("SUM-COUNT", "SUMM-NBR-OF-RECORDS matches the state's count mode"),
    ("SUM-NEGATIVE", "Negative report flag"),
    ("COVER", "Cover sheet figures equal the summary record"),
])
SEV_ORDER = {"ERROR": 0, "WARN": 1, "INFO": 2}


class Finding(object):
    __slots__ = ("sev", "check", "recno", "field", "msg")

    def __init__(self, sev, check, recno, field, msg):
        self.sev, self.check, self.recno, self.field, self.msg = sev, check, recno, field, msg

    def as_dict(self):
        return {"severity": self.sev, "check": self.check, "record": self.recno,
                "field": self.field, "message": self.msg}

    def line(self):
        where = "rec %d" % self.recno if self.recno else "file"
        if self.field:
            where += " " + self.field
        return "%s: %s" % (where, self.msg)


class Rec(object):
    """One 625-byte record with named field access."""
    __slots__ = ("no", "raw", "tr", "_f")

    def __init__(self, no, raw):
        self.no, self.raw, self.tr = no, raw, raw[:1]
        self._f = {f[0]: f for f in LAYOUT.get(self.tr, []) if f[0] != "FILLER"}

    def get(self, name):
        f = self._f[name]
        return self.raw[f[1] - 1:f[2]]

    def s(self, name):
        return self.get(name).strip()

    def num(self, name):
        v = self.get(name)
        return int(v) if v.isdigit() else 0

    def span(self, name, width):
        start = self._f[name][1] - 1
        return self.raw[start:start + width]


def money(cents):
    return "${:,.2f}".format(cents / 100.0)


def shares(units):
    return "{:,.4f}".format(units / 10000.0)


def sensitive(field):
    return any(tag in field for tag in SENSITIVE)


def bad_chars(value, pattern):
    return sorted(set(re.sub(pattern, "", value)))


# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------
def load_rules(path):
    with open(path, "r") as fh:
        data = json.load(fh)
    default = data.get("default", {})
    out = {}
    for code, row in data.get("states", {}).items():
        merged = dict(default)
        merged.update(row)
        out[code.upper()] = merged
    return out


def load_state_codes(path):
    """CSV with columns state, code_type (PROPERTY|RELATIONSHIP), code, status (ALLOW|WARN|BLOCK)[, note]."""
    table = {}
    with open(path, "r", newline="") as fh:
        rows = [r for r in csv.reader(fh) if r and not r[0].lstrip().startswith("#")]
    if not rows:
        raise ValueError("%s is empty" % path)
    header = [h.strip().lower().replace(" ", "_") for h in rows[0]]
    need = ("state", "code_type", "code", "status")
    missing = [c for c in need if c not in header]
    if missing:
        raise ValueError("%s: missing column(s) %s; expected state,code_type,code,status[,note]"
                         % (path, ", ".join(missing)))
    idx = {c: header.index(c) for c in header}
    for n, row in enumerate(rows[1:], 2):
        row = row + [""] * (len(header) - len(row))
        state = row[idx["state"]].strip().upper()
        ctype = row[idx["code_type"]].strip().upper()
        ctype = "PROPERTY" if ctype.startswith("PROP") else "RELATIONSHIP" if ctype.startswith("REL") else ctype
        status = row[idx["status"]].strip().upper()
        code = row[idx["code"]].strip().upper()
        if ctype not in ("PROPERTY", "RELATIONSHIP") or status not in ("ALLOW", "WARN", "BLOCK"):
            raise ValueError("%s line %d: code_type must be PROPERTY or RELATIONSHIP and status ALLOW, WARN or BLOCK"
                             % (path, n))
        note = row[idx["note"]].strip() if "note" in idx else ""
        table.setdefault((state, ctype), {})[code] = (status, note)
    return table


def state_from_name(path, known):
    tokens = re.split(r"[^A-Za-z0-9]+", os.path.basename(path))
    hits = sorted(set(t for t in tokens if len(t) == 2 and t.isupper() and t in known))
    return hits[0] if len(hits) == 1 else None


# ---------------------------------------------------------------------------
# Checker
# ---------------------------------------------------------------------------
class Checker(object):
    def __init__(self, path, data, state=None, state_source="", rules=None, state_codes=None,
                 production=False, require_tin=(), cover=None, today=None):
        self.path, self.data = path, data
        self.state, self.state_source = state, state_source
        self.rules = rules or {}
        self.state_codes = state_codes
        self.production = production
        self.require_tin = set(require_tin)
        self.cover = cover or {}
        self.today = today or datetime.date.today()
        self.findings = []
        self.skipped = {}
        self.reports = []
        self.records = []

    # -- plumbing ----------------------------------------------------------
    def add(self, sev, check, rec, field, msg):
        self.findings.append(Finding(sev, check, rec.no if rec is not None else 0, field, msg))

    def err(self, check, rec, field, msg):
        self.add("ERROR", check, rec, field, msg)

    def warn(self, check, rec, field, msg):
        self.add("WARN", check, rec, field, msg)

    def info(self, check, rec, field, msg):
        self.add("INFO", check, rec, field, msg)

    def state_rule(self):
        return self.rules.get(self.state) if self.state else None

    # -- file level --------------------------------------------------------
    def split(self):
        data = self.data
        bad = sorted(set(b for b in bytearray(data) if (b < 32 and b not in (10, 13)) or b > 126))
        if bad:
            self.err("FILE-ASCII", None, "", "%d byte value(s) outside printable ASCII: %s"
                     % (len(bad), ", ".join("0x%02X" % b for b in bad[:8])))
        text = data.decode("latin-1")
        if not text:
            self.err("FILE-STRUCTURE", None, "", "file is empty")
            return []
        if "\r\n" in text:
            parts = text.split("\r\n")
            if parts[-1] == "":
                parts.pop()
            else:
                self.warn("FILE-CRLF", None, "", "last record is not followed by CR LF")
            stray = sum(p.count("\r") + p.count("\n") for p in parts)
            if stray:
                self.err("FILE-CRLF", None, "", "%d stray CR or LF inside records" % stray)
        elif "\n" in text or "\r" in text:
            self.err("FILE-CRLF", None, "", "records are separated by a bare LF or CR, not CR LF")
            parts = [p for p in re.split(r"\r|\n", text)]
            if parts and parts[-1] == "":
                parts.pop()
        else:
            self.err("FILE-CRLF", None, "", "no CR LF record separators found")
            parts = [text[i:i + RECLEN] for i in range(0, len(text), RECLEN)]
        recs = []
        for no, raw in enumerate(parts, 1):
            if len(raw) != RECLEN:
                self.err("FILE-RECLEN", None, "", "rec %d is %d bytes, not %d" % (no, len(raw), RECLEN))
            rec = Rec(no, raw.ljust(RECLEN)[:RECLEN] if len(raw) != RECLEN else raw)
            if rec.tr not in VALID_TR or not rec.tr:
                self.err("FILE-TRCODE", rec, "TR-CODE", "'%s' is not a NAUPA II record type%s"
                         % (rec.tr, " (4, 7 and 8 are reserved)" if rec.tr in "478" and rec.tr else ""))
                continue
            recs.append(rec)
        return recs

    def segment(self, recs):
        reports, cur = [], None
        for rec in recs:
            if rec.tr == "1":
                if cur is not None:
                    self.err("FILE-STRUCTURE", rec, "", "HOLDER record found before the previous report's SUMINFO")
                    reports.append(cur)
                cur = {"holder": rec, "records": [rec], "summary": None}
            elif cur is None:
                self.err("FILE-STRUCTURE", rec, "", "%s record appears before any HOLDER record"
                         % RECORD_NAMES[rec.tr])
            else:
                cur["records"].append(rec)
                if rec.tr == "9":
                    cur["summary"] = rec
                    reports.append(cur)
                    cur = None
        if cur is not None:
            self.err("FILE-STRUCTURE", cur["holder"], "", "report has no SUMINFO record")
            reports.append(cur)
        if not reports and recs:
            self.err("FILE-STRUCTURE", None, "", "file has no HOLDER record")
        return reports

    # -- generic field rules -----------------------------------------------
    def check_fields(self, rec):
        for name, start, end, typ, req, kind, _note in LAYOUT[rec.tr]:
            v = rec.raw[start - 1:end]
            blank = v.strip() == ""
            if kind == "filler":
                if not blank:
                    self.err("FMT-CHAR", rec, "FILLER", "filler bytes %d-%d are not all spaces" % (start, end))
                continue
            if kind in ("tr", "datepart"):
                continue
            shown = "<not shown>" if sensitive(name) else "'%s'" % v
            if req == "M" and blank:
                self.err("FMT-MANDATORY", rec, name, "mandatory field is blank")
                continue
            if kind in ("num", "num_blank", "num_blankwarn"):
                if blank:
                    if kind == "num":
                        self.err("FMT-NUMERIC", rec, name, "numeric field is space-filled; it must be zero-filled")
                    elif kind == "num_blankwarn":
                        self.warn("FMT-NUMERIC", rec, name, "numeric field is space-filled; the spec asks for zero fill")
                elif not v.isdigit():
                    self.err("FMT-NUMERIC", rec, name, "%s is not right-justified zero-filled digits" % shown)
                continue
            if kind == "tin":
                self.check_tin(rec, name, v)
                continue
            if blank:
                continue
            if v[0] == " " and len(v) > 1:
                self.err("FMT-CHAR", rec, name, "character field is not left-justified")
            if kind == "name":
                bad = bad_chars(v, r"[A-Z0-9 &]")
                if bad:
                    self.err("FMT-NAME", rec, name, "characters not allowed in a name field: %s"
                             % " ".join(repr(c) for c in bad))
            elif kind in ("addr", "city", "county"):
                pattern = {"addr": r"[A-Z0-9 &]", "city": r"[A-Z0-9 ]", "county": r"[A-Z ]"}[kind]
                bad = bad_chars(v, pattern)
                if bad:
                    self.warn("FMT-ADDRESS", rec, name, "characters outside the spec's acceptable values: %s"
                              % " ".join(repr(c) for c in bad))
            elif kind == "email":
                if "@" not in v.strip() or " " in v.strip():
                    self.warn("FMT-CHAR", rec, name, "does not look like an email address")
            elif kind == "year":
                if not v.isdigit():
                    self.err("HOLDER-FIELDS", rec, name, "%s is not a 4-digit year" % shown)
                elif not (1990 <= int(v) <= self.today.year + 1):
                    self.warn("HOLDER-FIELDS", rec, name, "report year %s looks wrong" % v)

    def check_tin(self, rec, name, v):
        if v.strip() == "":
            return
        if "-" in v:
            self.err("FMT-TIN", rec, name, "tax ID contains a hyphen")
        elif not v.isdigit():
            self.err("FMT-TIN", rec, name, "tax ID is not 9 digits or blank")
        elif len(set(v)) == 1 or v == "123456789":
            self.warn("FMT-TIN", rec, name, "tax ID is a placeholder value; leave it blank when unknown")

    def check_dates(self, rec):
        for label, first, level in DATE_GROUPS.get(rec.tr, []):
            raw = rec.span(first, 8)
            hide = sensitive(label)
            if raw.strip() == "":
                if level == "M":
                    self.err("FMT-DATE", rec, label, "mandatory date is blank")
                elif level == "R":
                    owner = rec.get("PROP-OWNER-TYPE-CODE") if rec.tr == "2" else ""
                    sev = "WARN" if owner == "AP" else "ERROR"
                    self.add(sev, "FMT-DATE", rec, label, "last activity date is blank; the spec says it is required")
                continue
            shown = "<not shown>" if hide else "'%s'" % raw
            if raw == "00000000":
                # Required dates: zeros mean the date is missing. Optional dates: some vendor
                # output zero-fills them and states accept it, so report without failing.
                if level == "O":
                    self.warn("FMT-DATE", rec, label, "optional date is all zeros; write spaces when there is no date")
                elif level == "R" and rec.tr == "2" and rec.get("PROP-OWNER-TYPE-CODE") == "AP":
                    self.warn("FMT-DATE", rec, label, "last activity date is all zeros on an aggregate record")
                else:
                    self.err("FMT-DATE", rec, label, "required date is all zeros")
                continue
            if not raw.isdigit():
                self.err("FMT-DATE", rec, label, "%s is not CCYYMMDD" % shown)
                continue
            try:
                value = datetime.date(int(raw[:4]), int(raw[4:6]), int(raw[6:8]))
            except ValueError:
                self.err("FMT-DATE", rec, label, "%s is not a real calendar date" % shown)
                continue
            if value > self.today and "EXPIRED" not in label:
                self.warn("FMT-DATE", rec, label, "date is in the future")
            elif value.year < 1800:
                self.warn("FMT-DATE", rec, label, "year %d looks wrong" % value.year)
        if rec.tr == "2":
            start, end = rec.span("PROP-ST-TRANS-DATE-CCYY", 8), rec.span("PROP-EN-TRANS-DATE-CCYY", 8)
            if start.isdigit() and end.isdigit() and end != "00000000" and end < start:
                self.warn("FMT-DATE", rec, "PROP-EN-TRANS-DATE", "ending transaction date is before the starting date")

    def check_location(self, rec, state_f, zip_f, country_f):
        state, zipc, country = rec.s(state_f), rec.get(zip_f), rec.s(country_f)
        foreign = country not in ("", "USA")
        if country:
            if not re.match(r"^[A-Z]{3}$", country):
                self.err("FMT-COUNTRY", rec, country_f, "'%s' is not a 3-letter country code" % country)
            elif country not in ISO_ALPHA3:
                self.warn("FMT-COUNTRY", rec, country_f, "'%s' is not an ISO 3166-1 alpha-3 code" % country)
        if state:
            if state not in US_STATES:
                if foreign:
                    self.warn("FMT-STATE", rec, state_f, "'%s': the spec asks for a blank state outside the US" % state)
                else:
                    self.err("FMT-STATE", rec, state_f, "'%s' is not a US postal abbreviation" % state)
            elif foreign:
                self.warn("FMT-STATE", rec, state_f, "US state '%s' with country '%s'" % (state, country))
        if zipc.strip() == "":
            return
        if "-" in zipc:
            self.err("FMT-ZIP", rec, zip_f, "'%s' contains a hyphen; write ZIP+4 as 9 digits" % zipc)
        elif foreign:
            return
        elif re.match(r"^\d{5} {4}$", zipc):
            if zipc[:5] == "00000":
                self.warn("FMT-ZIP", rec, zip_f, "ZIP is 00000; leave it blank when unknown")
        elif re.match(r"^\d{9}$", zipc):
            if zipc[5:] == "0000":
                self.err("FMT-ZIP", rec, zip_f, "'%s': a 5-digit ZIP must be space-filled, not zero-filled" % zipc)
        elif not state and not country and re.search(r"[A-Z]", zipc):
            self.warn("FMT-ZIP", rec, zip_f, "'%s' looks like a foreign postal code but the country is blank" % zipc)
        else:
            self.err("FMT-ZIP", rec, zip_f, "'%s' is not 5 digits + 4 spaces or 9 digits" % zipc)

    def check_the(self, rec, field, business):
        prefix_field = field.replace("-LAST", "-PREFIX")
        if prefix_field != field and rec.s(prefix_field) == "THE":
            self.err("NAME-THE", rec, prefix_field, '"THE" is in the prefix field; it belongs at the end of the last-name field')
        words = rec.s(field).split()
        if not words:
            return
        if words[0] == "THE" and len(words) > 1:
            sev = "ERROR" if business else "WARN"
            self.add(sev, "NAME-THE", rec, field, '"THE" is the first word; move it to the end of the name')
        elif len(words) > 2 and words[1] == "THE" and words[0] in NAME_PREFIX_WORDS:
            self.warn("NAME-THE", rec, field, '"THE" follows the prefix %s; it should still go to the end' % words[0])

    # -- record level ------------------------------------------------------
    def check_holder(self, rec):
        if rec.get("HOLDER-TAXID").isdigit() and int(rec.get("HOLDER-TAXID")) == 0:
            self.err("FMT-TIN", rec, "HOLDER-TAXID", "holder FEIN is all zeros")
        rtype = rec.get("HOLDER-RPT-TYPE")
        if rtype not in ("A", "R", "T"):
            self.err("HOLDER-RPT-TYPE", rec, "HOLDER-RPT-TYPE", "'%s' is not A (advertising), R (remittance) or T (test)" % rtype)
        elif rtype == "T":
            if self.production:
                self.err("HOLDER-RPT-TYPE", rec, "HOLDER-RPT-TYPE", "T marks a test file; a file being filed must be A or R")
            else:
                self.info("HOLDER-RPT-TYPE", rec, "HOLDER-RPT-TYPE",
                          "T = test file (spec p.5). The state will not treat it as a report; a real filing must be A or R")
        number = rec.get("HOLDER-RPT-NUMBER")
        if not (number.isdigit() and 1 <= int(number) <= 99):
            self.err("HOLDER-FIELDS", rec, "HOLDER-RPT-NUMBER", "'%s' is not 01-99" % number)
        if rec.get("HOLDER-RPT-FORMAT") != "R":
            self.err("HOLDER-FIELDS", rec, "HOLDER-RPT-FORMAT", "'%s' must be R" % rec.get("HOLDER-RPT-FORMAT"))
        sic = rec.get("HOLDER-SIC-CODE")
        if sic.isdigit() and int(sic) < 111:
            self.warn("HOLDER-FIELDS", rec, "HOLDER-SIC-CODE", "'%s' is below 0111; leave it blank when unknown" % sic)
        self.check_the(rec, "HOLDER-NAME", True)
        for st in ("HOLDER-INCORPORATED-STATE", "HOLDER-STATE"):
            if rec.s(st) and rec.s(st) not in US_STATES:
                self.warn("FMT-STATE", rec, st, "'%s' is not a US postal abbreviation" % rec.s(st))
        self.check_location(rec, "HOLDER-CONTACT1-STATE", "HOLDER-CONTACT1-ZIP", "HOLDER-CONTACT1-COUNTRY")
        self.check_location(rec, "HOLDER-CONTACT2-STATE", "HOLDER-CONTACT2-ZIP", "HOLDER-CONTACT2-COUNTRY")
        for ext in ("HOLDER-CONTACT1-TEL-EXTENSION", "HOLDER-CONTACT2-TEL-EXTENSION"):
            if rec.get(ext) == "0000":
                self.warn("FMT-CHAR", rec, ext, "extension is zero-filled; space fill when there is none")

    def check_property(self, rec, rtype):
        if rec.get("PROP-OWNER-TYPE") != "P":
            self.err("PROP-FIELDS", rec, "PROP-OWNER-TYPE", "'%s' must be P" % rec.get("PROP-OWNER-TYPE"))
        name_id = rec.get("PROP-NAME-ID")
        if name_id not in ("C", " "):
            self.err("PROP-FIELDS", rec, "PROP-NAME-ID", "'%s' must be C or space" % name_id)
        last, first = rec.s("PROP-OWNER-NAME-LAST"), rec.s("PROP-OWNER-NAME-FIRST")
        owner = rec.get("PROP-OWNER-TYPE-CODE")
        self.check_the(rec, "PROP-OWNER-NAME-LAST", name_id == "C")
        if owner not in OWNER_TYPE_CODES:
            self.err("CODE-OWNERTYPE", rec, "PROP-OWNER-TYPE-CODE", "'%s' is not AP, OT or UN" % owner)
        if (last == "AGGREGATE") != (owner == "AP"):
            self.err("PROP-FIELDS", rec, "PROP-OWNER-TYPE-CODE",
                     "owner name AGGREGATE and owner type AP must be used together (type is '%s')" % owner)
        if (last == "UNKNOWN") != (owner == "UN"):
            self.warn("PROP-FIELDS", rec, "PROP-OWNER-TYPE-CODE",
                      "owner name UNKNOWN and owner type UN are normally used together (type is '%s')" % owner)
        if owner == "OT" and name_id == " " and last:
            words = last.split()
            if not first and len(words) == 1:
                self.warn("NAME-SHAPE", rec, "PROP-OWNER-NAME-LAST",
                          "single-word name with no first name; set PROP-NAME-ID to C if this is a business")
            elif not first and len(words) > 1:
                self.warn("NAME-SHAPE", rec, "PROP-OWNER-NAME-LAST",
                          "several words in LAST and no first name; split an individual's name, or set PROP-NAME-ID to C")
        for f in ("PROP-OWNER-ADDRESS1", "PROP-OWNER-ADDRESS2", "PROP-OWNER-ADDRESS3", "PROP-OWNER-CITY"):
            if rec.s(f) in ("UNKNOWN", "ADDRESS UNKNOWN", "CITY UNKNOWN"):
                self.err("PROP-FIELDS", rec, f, "unknown address or city must be space-filled, not written as UNKNOWN")
        self.check_location(rec, "PROP-OWNER-STATE", "PROP-OWNER-ZIP", "PROP-OWNER-COUNTRY")
        ptype = rec.get("PROP-PROPERTY-TYPE")
        if ptype in self.require_tin and owner == "OT" and not rec.s("PROP-OWNER-TAXID"):
            self.err("FMT-TIN", rec, "PROP-OWNER-TAXID", "tax ID is required for %s by --require-tin" % ptype)

        # amounts
        rep, ded, adv = rec.num("PROP-AMOUNT-REPORTED"), rec.num("PROP-DEDUCTION-AMOUNT"), rec.num("PROP-AMOUNT-ADVERTISED")
        add, dele, rem = rec.num("PROP-ADDITION-AMOUNT"), rec.num("PROP-DELETION-AMOUNT"), rec.num("PROP-AMOUNT-REMITTED")
        if adv != rep - ded:
            self.err("PROP-MATH", rec, "PROP-AMOUNT-ADVERTISED", "advertised %s is not reported %s - deduction %s"
                     % (money(adv), money(rep), money(ded)))
        expected = max(adv + add - dele, 0)
        if rtype == "A":
            # Nothing is remitted on an advertising report, so the rule is zero. The spec's
            # formula has no stated exception, so the formula value is reported, not failed.
            if rem == 0:
                pass
            elif rem == expected:
                self.warn("PROP-MATH", rec, "PROP-AMOUNT-REMITTED",
                          "remitted %s on a type A report; nothing is remitted yet, so this should be zero" % money(rem))
            else:
                self.err("PROP-MATH", rec, "PROP-AMOUNT-REMITTED",
                         "remitted %s on a type A report is neither 0 nor advertised + addition - deletion (%s)"
                         % (money(rem), money(expected)))
        elif rem != expected:
            self.err("PROP-MATH", rec, "PROP-AMOUNT-REMITTED",
                     "remitted %s is not advertised + addition - deletion (%s)" % (money(rem), money(expected)))

        # adjustment codes
        nsh, ash, dsh, rsh = (rec.num("PROP-NUMBER-OF-SHARES"), rec.num("PROP-ADD-SHARES"),
                              rec.num("PROP-DEL-SHARES"), rec.num("PROP-REM-SHARES"))
        for field, codes, needed in (
                ("PROP-DEDUCTION-TYPE", DEDUCTION_CODES, ded > 0),
                ("PROP-ADDITION-TYPE", ADDITION_CODES, add > 0 or ash > 0),
                ("PROP-DELETION-TYPE", DELETION_CODES, dele > 0 or dsh > 0)):
            code = rec.s(field)
            if needed and not code:
                self.err("PROP-ADJ-CODES", rec, field, "code is blank but the matching amount or shares are above zero")
            elif code and code not in codes:
                self.err("PROP-ADJ-CODES", rec, field, "'%s' is not one of %s" % (code, " ".join(sorted(codes))))
            elif code and not needed:
                self.warn("PROP-ADJ-CODES", rec, field, "code '%s' is set but the matching amount and shares are zero" % code)

        # interest
        flag, rate = rec.get("PROP-INTEREST-FLAG"), rec.get("PROP-INTEREST-RATE")
        if flag not in ("Y", "N"):
            sev = "WARN" if flag == " " else "ERROR"
            self.add(sev, "PROP-INTEREST", rec, "PROP-INTEREST-FLAG", "'%s' should be Y or N" % flag)
        if flag == "Y" and not (rate.isdigit() and int(rate) > 0):
            self.err("PROP-INTEREST", rec, "PROP-INTEREST-RATE", "interest flag is Y but no rate is given")
        if flag != "Y" and rate.isdigit() and int(rate) > 0:
            self.warn("PROP-INTEREST", rec, "PROP-INTEREST-RATE", "a rate is given but the interest flag is not Y")

        # shares
        if rtype != "A" and (nsh or ash or dsh or rsh) and rsh != nsh + ash - dsh:
            self.warn("PROP-SHARES", rec, "PROP-REM-SHARES", "remitted shares %s are not number %s + added %s - deleted %s"
                      % (shares(rsh), shares(nsh), shares(ash), shares(dsh)))

    def check_code(self, check, rec, field, ctype, national):
        code = rec.s(field)
        if not code:
            self.err(check, rec, field, "code is blank")
            return
        if ctype == "PROPERTY" and not re.match(r"^[A-Z0-9]{4}$", code):
            self.err(check, rec, field, "'%s' is not a 4-character code" % code)
            return
        table = self.state_codes.get((self.state, ctype)) if (self.state_codes and self.state) else None
        if table is not None:
            status, note = table.get(code, (None, ""))
            tail = " (%s)" % note if note else ""
            if status is None:
                self.err(check, rec, field, "'%s' is not on %s's accepted list" % (code, self.state))
            elif status == "BLOCK":
                self.err(check, rec, field, "'%s' is BLOCK for %s%s" % (code, self.state, tail))
            elif status == "WARN":
                self.warn(check, rec, field, "'%s' is WARN for %s%s" % (code, self.state, tail))
            return
        if code not in national:
            extra = ""
            if ctype == "PROPERTY" and code[:2] in ("VC", "DC"):
                extra = "; this family comes from NAUPA III drafts and is not accepted everywhere"
            self.warn(check, rec, field,
                      "'%s' is not in the national NAUPA II table; confirm it against %s accepted list%s"
                      % (code, (self.state + "'s") if self.state else "the state's", extra))

    def check_aggregates(self, props):
        rule = (self.state_rule() or {}).get("aggregate")
        seen_detail = set()
        for rec in props:
            ptype = rec.get("PROP-PROPERTY-TYPE")
            owner = rec.get("PROP-OWNER-TYPE-CODE")
            if owner != "AP":
                seen_detail.add(ptype)
                if ptype[2:] == "99" and ptype[:2] in AGGREGATE_FAMILIES:
                    self.warn("AGG-RULES", rec, "PROP-PROPERTY-TYPE",
                              "%s is an aggregate code but the owner type is '%s'" % (ptype, owner))
                continue
            if ptype in seen_detail:
                self.warn("AGG-RULES", rec, "PROP-SEQUENCE-NUMBER",
                          "aggregate record should be the first property record within its property type (%s)" % ptype)
            if ptype[:2] in AGGREGATE_FAMILIES and ptype[2:] != "99":
                self.warn("AGG-RULES", rec, "PROP-PROPERTY-TYPE",
                          "aggregate record uses %s; the NAUPA aggregate code for this family is %s99 - confirm which the state expects"
                          % (ptype, ptype[:2]))
            desc = rec.s("PROP-DESCRIPTION")
            parts = re.findall(r"(\d+)\s*-\s*([A-Z0-9]{4})", desc)
            count = sum(int(n) for n, _ in parts)
            if not desc:
                self.warn("AGG-RULES", rec, "PROP-DESCRIPTION",
                          "blank; an aggregate record lists the number of properties combined, e.g. 15-AC01, 10-AC02")
            elif not parts or not re.match(r"^\d+\s*-\s*[A-Z0-9]{4}(\s*,\s*\d+\s*-\s*[A-Z0-9]{4})*$", desc):
                self.warn("AGG-RULES", rec, "PROP-DESCRIPTION",
                          "'%s' is not in the count-code form, e.g. 15-AC01, 10-AC02" % desc)
            amount = rec.num("PROP-AMOUNT-REPORTED")
            if not self.state:
                continue
            if rule is None:
                self.warn("AGG-RULES", rec, "", "no aggregation rule on file for %s" % self.state)
                continue
            policy, published = rule.get("policy"), rule.get("published", "")
            quoted = ' (NAUPA lists "%s")' % published.split("*")[0].strip() if published else ""
            if policy == "not_allowed":
                self.err("AGG-RULES", rec, "", "%s does not provide for aggregate reporting%s; report each owner"
                         % (self.state, quoted))
                continue
            if policy == "authorization":
                self.warn("AGG-RULES", rec, "", "%s allows aggregation only with the state's authorization%s"
                          % (self.state, quoted))
                continue
            if policy == "unpublished":
                self.warn("AGG-RULES", rec, "", "%s publishes no aggregate amount; contact the state" % self.state)
                continue
            limit = int(round(float(rule.get("limit", 0)) * 100))
            if rule.get("no_securities") and (ptype[:2] == "SC" or rec.num("PROP-NUMBER-OF-SHARES")):
                self.err("AGG-RULES", rec, "", "%s does not allow securities to be aggregated" % self.state)
            if rule.get("unknown_owner_only"):
                self.info("AGG-RULES", rec, "", "%s limits aggregation to property whose owner is unknown%s"
                          % (self.state, quoted))
            if count:
                if amount > count * limit:
                    self.err("AGG-RULES", rec, "PROP-AMOUNT-REPORTED",
                             "%s for %d items averages more than %s's %s per-item limit"
                             % (money(amount), count, self.state, money(limit)))
            elif amount > limit:
                need = -(-amount // limit) if limit else 0
                self.warn("AGG-RULES", rec, "PROP-AMOUNT-REPORTED",
                          "%s is above %s's %s per-item limit unless it combines at least %d items; the description gives no count"
                          % (money(amount), self.state, money(limit), need))

    # -- report level ------------------------------------------------------
    def check_report(self, rep):
        holder, summary, records = rep["holder"], rep["summary"], rep["records"]
        rtype = holder.get("HOLDER-RPT-TYPE")
        for rec in records:
            self.check_fields(rec)
            self.check_dates(rec)
        self.check_holder(holder)

        props = [r for r in records if r.tr == "2"]
        counts = Counter(r.tr for r in records)
        rule = self.state_rule() or {}

        # order and sequences
        cur, expect, padd_next, tang_next, secr_seen = None, 1, 1, 1, 0
        for rec in records[1:]:
            if rec.tr == "2":
                seq = rec.get("PROP-SEQUENCE-NUMBER")
                if seq.isdigit() and int(seq) != expect:
                    self.err("SEQ-PROPERTY", rec, "PROP-SEQUENCE-NUMBER", "'%s' but %06d was expected" % (seq, expect))
                    expect = int(seq)
                expect += 1
                cur, padd_next, tang_next, secr_seen = rec, 1, 1, 0
                self.check_property(rec, rtype)
                self.check_code("CODE-PROPERTY", rec, "PROP-PROPERTY-TYPE", "PROPERTY", PROPERTY_TYPE_CODES)
                self.check_code("CODE-RELATIONSHIP", rec, "PROP-RELATIONSHIP-CODE", "RELATIONSHIP", RELATIONSHIP_CODES)
            elif rec.tr in "356":
                seq_field = "PADD-SEQUENCE-NUMBER" if rec.tr == "3" else "PROP-SEQUENCE-NUMBER"
                if cur is None:
                    self.err("FILE-STRUCTURE", rec, "", "%s record does not follow a PROPERTY record" % RECORD_NAMES[rec.tr])
                elif rec.get(seq_field) != cur.get("PROP-SEQUENCE-NUMBER"):
                    self.err("FILE-STRUCTURE", rec, seq_field, "'%s' does not match the property record before it ('%s')"
                             % (rec.get(seq_field), cur.get("PROP-SEQUENCE-NUMBER")))
                if rec.tr == "3":
                    if rec.get("PADD-OWNER-TYPE") != "A":
                        self.err("PROP-FIELDS", rec, "PADD-OWNER-TYPE", "'%s' must be A" % rec.get("PADD-OWNER-TYPE"))
                    if rec.get("PADD-NAME-ID") not in ("C", " "):
                        self.err("PROP-FIELDS", rec, "PADD-NAME-ID", "'%s' must be C or space" % rec.get("PADD-NAME-ID"))
                    if rec.get("PADD-SEQ-NUMBER").isdigit() and int(rec.get("PADD-SEQ-NUMBER")) != padd_next:
                        self.err("SEQ-CHILD", rec, "PADD-SEQ-NUMBER", "'%s' but %03d was expected"
                                 % (rec.get("PADD-SEQ-NUMBER"), padd_next))
                    padd_next += 1
                    if rec.get("PADD-OWNER-TYPE-CODE") not in OWNER_TYPE_CODES:
                        self.err("CODE-OWNERTYPE", rec, "PADD-OWNER-TYPE-CODE", "'%s' is not AP, OT or UN"
                                 % rec.get("PADD-OWNER-TYPE-CODE"))
                    self.check_the(rec, "PADD-OWNER-NAME-LAST", rec.get("PADD-NAME-ID") == "C")
                    self.check_location(rec, "PADD-OWNER-STATE", "PADD-OWNER-ZIP", "PADD-OWNER-COUNTRY")
                    self.check_code("CODE-RELATIONSHIP", rec, "PADD-RELATIONSHIP-CODE", "RELATIONSHIP", RELATIONSHIP_CODES)
                elif rec.tr == "5":
                    secr_seen += 1
                    if secr_seen > 1:
                        self.err("SEQ-CHILD", rec, "", "more than one SECURITIES record for the same property")
                    method = rec.s("SECR-DELIVERY-METHOD")
                    if method and method.upper() not in DELIVERY_CODES:
                        self.err("CODE-DELIVERY", rec, "SECR-DELIVERY-METHOD", "'%s' is not ACCOUNT, DTC, PHYSICAL or UNT" % method)
                    elif method and method != method.upper():
                        self.warn("CODE-DELIVERY", rec, "SECR-DELIVERY-METHOD", "'%s' should be upper case" % method)
                else:
                    if rec.get("TANG-SEQUENCE-NUMBER").isdigit() and int(rec.get("TANG-SEQUENCE-NUMBER")) != tang_next:
                        self.err("SEQ-CHILD", rec, "TANG-SEQUENCE-NUMBER", "'%s' but %03d was expected"
                                 % (rec.get("TANG-SEQUENCE-NUMBER"), tang_next))
                    tang_next += 1

        self.check_aggregates(props)

        suppressed = rule.get("suppressed_record_types", [])
        for tr in suppressed:
            if counts.get(tr):
                self.err("STATE-SUPPRESS", None, "", "%d %s record(s) present; %s"
                         % (counts[tr], RECORD_NAMES[tr], rule.get("suppression_note", "%s does not read them" % self.state)))

        totals = OrderedDict()
        if summary is not None:
            totals = self.check_summary(rep, props, counts, rule)
        rep.update({"type": rtype, "props": props, "counts": counts, "totals": totals})

    def check_summary(self, rep, props, counts, rule):
        summary = rep["summary"]
        pairs = [
            ("SUMM-AMOUNT-REPORTED", "PROP-AMOUNT-REPORTED", money),
            ("SUMM-DEDUCTION-AMOUNT", "PROP-DEDUCTION-AMOUNT", money),
            ("SUMM-AMOUNT-ADVERTISED", "PROP-AMOUNT-ADVERTISED", money),
            ("SUMM-ADDITION-AMOUNT", "PROP-ADDITION-AMOUNT", money),
            ("SUMM-DELETION-AMOUNT", "PROP-DELETION-AMOUNT", money),
            ("SUMM-AMOUNT-REMITTED", "PROP-AMOUNT-REMITTED", money),
            ("SUMM-NBR-OF-SHARES", "PROP-NUMBER-OF-SHARES", shares),
            ("SUMM-SHARES-ADD", "PROP-ADD-SHARES", shares),
            ("SUMM-SHARES-DEL", "PROP-DEL-SHARES", shares),
            ("SUMM-SHARES-REMITTED", "PROP-REM-SHARES", shares),
        ]
        totals = OrderedDict()
        for sfield, pfield, fmt in pairs:
            total = sum(p.num(pfield) for p in props)
            totals[sfield] = summary.num(sfield)
            if summary.num(sfield) != total:
                self.err("SUM-TOTALS", summary, sfield, "%s but the property records add up to %s"
                         % (fmt(summary.num(sfield)), fmt(total)))
        if summary.num("SUMM-NBR-OF-PROPERTIES") != len(props):
            self.err("SUM-TOTALS", summary, "SUMM-NBR-OF-PROPERTIES", "%d but the file has %d PROPERTY records"
                     % (summary.num("SUMM-NBR-OF-PROPERTIES"), len(props)))

        # record count under the state's mode
        stated = summary.num("SUMM-NBR-OF-RECORDS")
        all_n = len(rep["records"])
        core_n = sum(counts.get(t, 0) for t in "1239")
        mode = rule.get("count_mode") if self.state and self.state in self.rules else None
        basis = rule.get("count_basis", "")
        detail = "all records %d, core records (TR1+TR2+TR3+TR9) %d" % (all_n, core_n)
        if mode == "ALL_PHYSICAL_RECORDS":
            if stated != all_n:
                self.err("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS", "%d but %s counts every record: expected %d (%s)"
                         % (stated, self.state, all_n, detail))
            elif basis == "Inferred" and all_n != core_n:
                self.info("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS",
                          "%s publishes no count rule; the all-records default was applied (basis: Inferred)" % self.state)
        elif mode == "CORE_RECORDS_ONLY":
            if stated != core_n:
                self.err("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS",
                         "%d but %s counts TR1+TR2+TR3+TR9 only: expected %d (%s)" % (stated, self.state, core_n, detail))
        else:
            who = ("%s has no count mode on file" % self.state) if self.state else "destination state not known"
            if stated not in (all_n, core_n):
                self.err("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS", "%d matches neither reading (%s)" % (stated, detail))
            elif all_n != core_n:
                reading = "all records" if stated == all_n else "core records only"
                self.warn("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS",
                          "%s; the count %d follows the '%s' reading (%s) and could not be confirmed" % (who, stated, reading, detail))
            elif self.state:
                self.info("SUM-COUNT", summary, "SUMM-NBR-OF-RECORDS",
                          "%s; the file has no TR5/TR6 records so both readings give %d" % (who, stated))

        flag = summary.get("SUMM-NEGATIVE-REPORT")
        if flag not in ("Y", " "):
            self.err("SUM-NEGATIVE", summary, "SUMM-NEGATIVE-REPORT", "'%s' must be Y or space" % flag)
        elif flag == "Y" and all_n != 2:
            self.err("SUM-NEGATIVE", summary, "SUMM-NEGATIVE-REPORT",
                     "negative report flag is Y but the report has %d records; a negative report is TR1 + TR9 only" % all_n)
        elif flag == " " and not props:
            self.warn("SUM-NEGATIVE", summary, "SUMM-NEGATIVE-REPORT", "no property records but the negative report flag is not Y")
        return totals

    def check_cover(self):
        if not self.cover:
            self.skipped["COVER"] = "no cover sheet figures given; see --cover-properties, --cover-reported, --cover-remitted"
            return
        props = sum(len(r.get("props", [])) for r in self.reports)
        reported = sum(r.get("totals", {}).get("SUMM-AMOUNT-REPORTED", 0) for r in self.reports)
        remitted = sum(r.get("totals", {}).get("SUMM-AMOUNT-REMITTED", 0) for r in self.reports)
        for key, actual, fmt in (("properties", props, str), ("reported", reported, money), ("remitted", remitted, money)):
            if key in self.cover and self.cover[key] != actual:
                self.err("COVER", None, "", "cover sheet %s %s does not equal the summary record %s"
                         % (key, fmt(self.cover[key]), fmt(actual)))

    def run(self):
        self.records = self.split()
        self.reports = self.segment(self.records)
        if len(self.reports) > 1:
            self.info("FILE-STRUCTURE", None, "", "%d holder reports in one file (spec Option 2); all must be for the same state"
                      % len(self.reports))
        for rep in self.reports:
            self.check_report(rep)
        self.check_cover()
        if not self.state:
            for check in ("STATE-SUPPRESS",):
                self.skipped[check] = "destination state not known; pass --state XX"
        return self

    # -- reporting ---------------------------------------------------------
    def status(self):
        out = OrderedDict()
        by_check = {}
        for f in self.findings:
            by_check.setdefault(f.check, []).append(f)
        for check in CHECKS:
            items = by_check.get(check, [])
            sevs = set(f.sev for f in items)
            if "ERROR" in sevs:
                out[check] = "FAIL"
            elif "WARN" in sevs:
                out[check] = "WARN"
            elif check in self.skipped:
                out[check] = "SKIP"
            else:
                out[check] = "PASS"
        return out

    def counts(self):
        c = Counter(f.sev for f in self.findings)
        return c.get("ERROR", 0), c.get("WARN", 0)

    def result(self):
        errors, warns = self.counts()
        return "FAIL" if errors else "WARN" if warns else "PASS"

    def cover_block(self):
        lines = []
        for n, rep in enumerate(self.reports, 1):
            h, totals = rep["holder"], rep.get("totals", {})
            lines.append("report %d: %s | FEIN %s-%s | year %s | type %s | report no. %s"
                         % (n, h.s("HOLDER-NAME"), h.get("HOLDER-TAXID"), h.get("HOLDER-TAXID-EXT"),
                            h.get("HOLDER-RPT-YEAR"), h.get("HOLDER-RPT-TYPE"), h.get("HOLDER-RPT-NUMBER")))
            lines.append("  contact: %s" % ("present" if h.s("HOLDER-CONTACT1-NAME") else "MISSING"))
            if rep["summary"] is None:
                continue
            neg = "Y" if rep["summary"].get("SUMM-NEGATIVE-REPORT") == "Y" else "N"
            lines.append("  properties %d | reported %s | remitted %s | shares remitted %s | negative report %s"
                         % (len(rep.get("props", [])), money(totals.get("SUMM-AMOUNT-REPORTED", 0)),
                            money(totals.get("SUMM-AMOUNT-REMITTED", 0)),
                            shares(totals.get("SUMM-SHARES-REMITTED", 0)), neg))
            by_type = OrderedDict()
            for p in rep.get("props", []):
                row = by_type.setdefault(p.get("PROP-PROPERTY-TYPE"), [0, 0])
                row[0] += 1
                row[1] += p.num("PROP-AMOUNT-REPORTED")
            if by_type:
                lines.append("  by property type: " + ", ".join(
                    "%s %d / %s" % (k, v[0], money(v[1])) for k, v in sorted(by_type.items())))
        return lines

    def render(self, max_examples):
        out = ["== %s" % os.path.basename(self.path)]
        if self.state:
            rule = self.state_rule() or {}
            out.append("   state %s (%s) | count mode %s (%s)" % (
                self.state, self.state_source, rule.get("count_mode", "not on file"), rule.get("count_basis", "-")))
        else:
            out.append("   state not known: state rules were not applied (pass --state XX)")
        if self.state_codes is None:
            out.append("   no state code table (--state-codes): codes were compared with the national NAUPA II tables only")
        elif self.state and not any(k[0] == self.state for k in self.state_codes):
            out.append("   the state code table has no rows for %s: national NAUPA II tables were used" % self.state)
        types = Counter(r.tr for r in self.records)
        out.append("   records: " + ", ".join("%s %d" % (RECORD_NAMES[t], types[t]) for t in RECORD_NAMES if types.get(t)))
        status = self.status()
        by_check = {}
        for f in self.findings:
            by_check.setdefault(f.check, []).append(f)
        for check, state in status.items():
            if state == "PASS" and not by_check.get(check):
                continue
            items = sorted(by_check.get(check, []), key=lambda f: (SEV_ORDER[f.sev], f.recno))
            tally = Counter(f.sev for f in items)
            label = ", ".join("%d %s" % (tally[s], s.lower()) for s in ("ERROR", "WARN", "INFO") if tally.get(s))
            if state == "SKIP":
                label = self.skipped[check]
            out.append("   %-5s %-18s %s%s" % (state, check, CHECKS[check], (" [%s]" % label) if label else ""))
            for f in items[:max_examples]:
                out.append("         %-5s %s" % (f.sev, f.line()))
            if len(items) > max_examples:
                out.append("         ... %d more" % (len(items) - max_examples))
        passed = [c for c, s in status.items() if s == "PASS"]
        out.append("   PASS  %d of %d checks" % (len(passed), len(status)))
        cover = self.cover_block()
        if cover:
            out.append("   the cover sheet must show:")
            out.extend("     " + line for line in cover)
        errors, warns = self.counts()
        out.append("   RESULT: %s (%d errors, %d warnings)" % (self.result(), errors, warns))
        return "\n".join(out)

    def as_dict(self):
        errors, warns = self.counts()
        return {"file": self.path, "state": self.state, "result": self.result(), "errors": errors, "warnings": warns,
                "checks": self.status(), "skipped": self.skipped,
                "record_counts": dict(Counter(RECORD_NAMES[r.tr] for r in self.records)),
                "findings": [f.as_dict() for f in self.findings]}


# ---------------------------------------------------------------------------
# Layout export and command line
# ---------------------------------------------------------------------------
def layout_markdown():
    out = []
    for tr, name in RECORD_NAMES.items():
        out.append("## TR%s %s\n" % (tr, name))
        out.append("| Field | From | To | Len | Type | M/R/O | Allowed values and notes |")
        out.append("|---|---:|---:|---:|:-:|:-:|---|")
        for field, start, end, typ, req, _kind, note in LAYOUT[tr]:
            out.append("| `%s` | %d | %d | %d | %s | %s | %s |" % (field, start, end, end - start + 1, typ, req, note))
        out.append("")
    return "\n".join(out)


def dollars(text):
    cleaned = text.replace("$", "").replace(",", "").strip()
    if not re.match(r"^\d+(\.\d{1,2})?$", cleaned):
        raise argparse.ArgumentTypeError("'%s' is not a dollar amount" % text)
    whole, _, frac = cleaned.partition(".")
    return int(whole) * 100 + int((frac + "00")[:2])


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Check NAUPA II holder report files against the 2019 NAUPA II spec and per-state rules.")
    ap.add_argument("files", nargs="*", help="NAUPA II files to check")
    ap.add_argument("--state", help="destination state (two letters). Default: read from the file name")
    ap.add_argument("--state-codes", help="CSV of accepted codes per state: state,code_type,code,status[,note]")
    ap.add_argument("--rules", default=os.path.join(here, "state_rules.json"), help="state rules file (default: state_rules.json beside the script)")
    ap.add_argument("--production", action="store_true", help="treat report type T (test) as an error")
    ap.add_argument("--require-tin", default="", help="comma-separated property type codes whose named owners must carry a tax ID")
    ap.add_argument("--cover-properties", type=int, help="property count printed on the cover sheet")
    ap.add_argument("--cover-reported", type=dollars, help="total amount reported printed on the cover sheet")
    ap.add_argument("--cover-remitted", type=dollars, help="total amount remitted printed on the cover sheet")
    ap.add_argument("--max-examples", type=int, default=5, help="findings shown per check (default 5)")
    ap.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    ap.add_argument("--json", action="store_true", help="write the full result as JSON")
    ap.add_argument("--layout-md", action="store_true", help="print the record layout as Markdown tables and exit")
    args = ap.parse_args(argv)

    if args.layout_md:
        print(layout_markdown())
        return 0
    if not args.files:
        ap.error("no files given")
    try:
        rules = load_rules(args.rules)
        state_codes = load_state_codes(args.state_codes) if args.state_codes else None
    except (IOError, OSError, ValueError) as exc:
        print("naupa2_check: %s" % exc, file=sys.stderr)
        return 2
    cover = {}
    if args.cover_properties is not None:
        cover["properties"] = args.cover_properties
    if args.cover_reported is not None:
        cover["reported"] = args.cover_reported
    if args.cover_remitted is not None:
        cover["remitted"] = args.cover_remitted
    known = set(rules) | US_STATES
    results, worst = [], 0
    for path in args.files:
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except (IOError, OSError) as exc:
            print("naupa2_check: %s" % exc, file=sys.stderr)
            return 2
        if args.state:
            state, source = args.state.upper(), "--state"
        else:
            state, source = state_from_name(path, known), "from the file name"
        chk = Checker(path, data, state=state, state_source=source, rules=rules, state_codes=state_codes,
                      production=args.production, cover=cover,
                      require_tin=[c.strip().upper() for c in args.require_tin.split(",") if c.strip()]).run()
        results.append(chk)
        errors, warns = chk.counts()
        if errors or (args.strict and warns):
            worst = 1
    if args.json:
        print(json.dumps([c.as_dict() for c in results], indent=2))
    else:
        print("\n\n".join(c.render(args.max_examples) for c in results))
        if len(results) > 1:
            tally = Counter(c.result() for c in results)
            print("\n%d files: %s" % (len(results), ", ".join("%d %s" % (tally[k], k) for k in ("PASS", "WARN", "FAIL") if tally.get(k))))
    return worst


if __name__ == "__main__":
    sys.exit(main())
