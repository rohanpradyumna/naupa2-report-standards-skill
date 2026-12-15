#!/usr/bin/env python3
"""Tests for naupa2_check.py. All data here is synthetic.

    python3 -m unittest test_naupa2_check -v      (run from this directory)
"""
import datetime
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import naupa2_check as nc  # noqa: E402

RULES = nc.load_rules(os.path.join(HERE, "state_rules.json"))
TODAY = datetime.date(2026, 12, 15)


def build(tr, **values):
    """Build one 625-byte record. Keys are field names with '-' written as '_'."""
    buf = [" "] * nc.RECLEN
    fields = {f[0]: f for f in nc.LAYOUT[tr]}
    given = {"TR-CODE": tr}
    given.update({k.replace("_", "-"): v for k, v in values.items()})
    for name, value in given.items():
        _, start, end, typ, _req, kind, _note = fields[name]
        width = end - start + 1
        text = str(value)
        if typ == "N" and kind != "tin" and text.strip() != "":
            text = text.rjust(width, "0")
        text = text.ljust(width)
        assert len(text) == width, "%s is too long" % name
        buf[start - 1:end] = list(text)
    return "".join(buf)


def holder(**over):
    base = dict(
        HOLDER_TAXID="123456780", HOLDER_TAXID_EXT="0001", HOLDER_RPT_YEAR="2026", HOLDER_RPT_TYPE="R",
        HOLDER_RPT_NUMBER="01", HOLDER_RPT_FORMAT="R", HOLDER_NAME="EXAMPLE HOLDINGS INC THE",
        HOLDER_CITY="SPRINGFIELD", HOLDER_STATE="IL", HOLDER_CONTACT1_NAME="PAT Q SAMPLE",
        HOLDER_CONTACT1_ADDR1="100 MAIN ST", HOLDER_CONTACT1_CITY="SPRINGFIELD", HOLDER_CONTACT1_STATE="IL",
        HOLDER_CONTACT1_ZIP="62701", HOLDER_CONTACT1_COUNTRY="USA", HOLDER_CONTACT1_TEL_AC="217",
        HOLDER_CONTACT1_TEL_NBR="5550100", HOLDER_CONTACT1_EMAIL="REPORTS@EXAMPLE.COM")
    base.update(over)
    return build("1", **base)


def prop(seq, **over):
    amount = over.pop("amount", 12500)
    base = dict(
        PROP_SEQUENCE_NUMBER=seq, PROP_OWNER_TYPE="P", PROP_OWNER_NAME_LAST="SAMPLE", PROP_OWNER_NAME_FIRST="ALEX",
        PROP_OWNER_ADDRESS1="1 TEST RD", PROP_OWNER_CITY="SPRINGFIELD", PROP_OWNER_STATE="IL",
        PROP_OWNER_ZIP="62701", PROP_OWNER_COUNTRY="USA", PROP_ST_TRANS_DATE_CCYY="2021",
        PROP_ST_TRANS_DATE_MM="06", PROP_ST_TRANS_DATE_DD="01", PROP_PROPERTY_TYPE="MS08",
        PROP_AMOUNT_REPORTED=amount, PROP_DEDUCTION_AMOUNT=0, PROP_AMOUNT_ADVERTISED=amount,
        PROP_ADDITION_AMOUNT=0, PROP_DELETION_AMOUNT=0, PROP_AMOUNT_REMITTED=amount, PROP_INTEREST_FLAG="N",
        PROP_INTEREST_RATE=0, PROP_NUMBER_OF_SHARES=0, PROP_ADD_SHARES=0, PROP_DEL_SHARES=0, PROP_REM_SHARES=0,
        PROP_UNEXCHANGED_SHARES=0, PROP_RELATIONSHIP_CODE="SO", PROP_OWNER_TYPE_CODE="OT")
    base.update(over)
    return build("2", **base)


def aggregate(seq, amount=100000, **over):
    base = dict(PROP_OWNER_NAME_LAST="AGGREGATE", PROP_OWNER_NAME_FIRST="", PROP_OWNER_ADDRESS1="", PROP_OWNER_CITY="",
                PROP_OWNER_STATE="", PROP_OWNER_ZIP="", PROP_OWNER_COUNTRY="", PROP_PROPERTY_TYPE="AC99",
                PROP_OWNER_TYPE_CODE="AP", PROP_DESCRIPTION="25-AC01", amount=amount)
    base.update(over)
    return prop(seq, **base)


def propadd(seq, n=1, **over):
    base = dict(PADD_SEQUENCE_NUMBER=seq, PADD_OWNER_TYPE="A", PADD_OWNER_NAME_LAST="SAMPLE", PADD_OWNER_NAME_FIRST="JO",
                PADD_RELATIONSHIP_CODE="JT", PADD_SEQ_NUMBER=n, PADD_OWNER_TYPE_CODE="OT")
    base.update(over)
    return build("3", **base)


def securities(seq, **over):
    base = dict(PROP_SEQUENCE_NUMBER=seq, SECR_ORIGINAL_SHRS_HELD=0, SECR_DELIVERY_METHOD="DTC")
    base.update(over)
    return build("5", **base)


def tangible(seq, n=1, **over):
    base = dict(PROP_SEQUENCE_NUMBER=seq, TANG_SEQUENCE_NUMBER=n, TANG_BOX_NUMBER="B17", TANG_DESCRIPTION="ONE ENVELOPE",
                TANG_UNPAID_RENT=0, TANG_DRILLING_FEES=0, TANG_OPENED_DATE_CCYY="2024", TANG_OPENED_DATE_MM="03",
                TANG_OPENED_DATE_DD="15")
    base.update(over)
    return build("6", **base)


def summary(records, count=None, **over):
    props = [r for r in records if r[0] == "2"]

    def total(name):
        f = {x[0]: x for x in nc.PROPERTY}[name]
        return sum(int(p[f[1] - 1:f[2]].strip() or 0) for p in props)

    base = dict(
        SUMM_NBR_OF_RECORDS=len(records) + 1 if count is None else count, SUMM_NBR_OF_PROPERTIES=len(props),
        SUMM_AMOUNT_REPORTED=total("PROP-AMOUNT-REPORTED"), SUMM_DEDUCTION_AMOUNT=total("PROP-DEDUCTION-AMOUNT"),
        SUMM_AMOUNT_ADVERTISED=total("PROP-AMOUNT-ADVERTISED"), SUMM_ADDITION_AMOUNT=total("PROP-ADDITION-AMOUNT"),
        SUMM_DELETION_AMOUNT=total("PROP-DELETION-AMOUNT"), SUMM_AMOUNT_REMITTED=total("PROP-AMOUNT-REMITTED"),
        SUMM_NBR_OF_SHARES=total("PROP-NUMBER-OF-SHARES"), SUMM_SHARES_ADD=total("PROP-ADD-SHARES"),
        SUMM_SHARES_DEL=total("PROP-DEL-SHARES"), SUMM_SHARES_REMITTED=total("PROP-REM-SHARES"),
        SUMM_SOFTWARE_VERSION="1.0", SUMM_CREATOR="EXAMPLE", SUMM_CREATOR_CONTACT="SUPPORT@EXAMPLE.COM")
    base.update(over)
    return build("9", **base)


def make(records, count=None, **summary_over):
    """records = holder + detail records; the summary record is appended."""
    full = list(records) + [summary(records, count, **summary_over)]
    return ("\r\n".join(full) + "\r\n").encode("ascii")


def run(data, state="HI", **kw):
    return nc.Checker("test.txt", data, state=state, state_source="test", rules=RULES, today=TODAY, **kw).run()


def one_of_each():
    return [holder(), prop(1, PROP_PROPERTY_TYPE="SD01"), propadd(1), securities(1), tangible(1)]


class LayoutTests(unittest.TestCase):
    def test_every_record_layout_covers_625_bytes_without_gaps(self):
        for tr, fields in nc.LAYOUT.items():
            pos = 1
            for name, start, end, _typ, _req, _kind, _note in fields:
                self.assertEqual(start, pos, "TR%s %s" % (tr, name))
                pos = end + 1
            self.assertEqual(pos, nc.RECLEN + 1, "TR%s" % tr)

    def test_national_code_table_sizes_match_the_spec(self):
        self.assertEqual(len(nc.PROPERTY_TYPE_CODES), 123)
        self.assertEqual(len(nc.RELATIONSHIP_CODES), 31)
        self.assertEqual(len(nc.ISO_ALPHA3), 249)

    def test_rules_cover_53_jurisdictions(self):
        self.assertEqual(len(RULES), 53)
        self.assertEqual(sorted(s for s, r in RULES.items() if r["count_mode"] == "CORE_RECORDS_ONLY"), ["CA", "FL"])
        self.assertEqual([s for s, r in RULES.items() if r["count_mode"] == "UNSET"], [])
        for state in ("DC", "PR", "VI"):
            self.assertEqual((RULES[state]["count_mode"], RULES[state]["count_basis"]), ("ALL_PHYSICAL_RECORDS", "Inferred"))
        self.assertEqual(RULES["TX"]["suppressed_record_types"], ["6"])
        self.assertEqual(sorted(s for s, r in RULES.items() if r["count_basis"] == "Explicit"), ["CA", "FL", "NC", "TX"])
        self.assertEqual(len([s for s, r in RULES.items() if r["count_basis"] == "Inferred"]), 49)
        for state, rule in RULES.items():
            self.assertIn("aggregate", rule, state)


class FileTests(unittest.TestCase):
    def test_clean_file_passes(self):
        chk = run(make([holder(), prop(1), prop(2, PROP_OWNER_ZIP="627011234")]))
        self.assertEqual(chk.result(), "PASS", [f.line() for f in chk.findings])

    def test_wrong_length_bare_lf_and_non_ascii_fail(self):
        data = make([holder(), prop(1)])
        self.assertEqual(run(data.replace(b"\r\n", b"\n")).status()["FILE-CRLF"], "FAIL")
        self.assertEqual(run(data[:700] + data[701:]).status()["FILE-RECLEN"], "FAIL")
        self.assertEqual(run(data[:100] + b"\xe9" + data[101:]).status()["FILE-ASCII"], "FAIL")

    def test_reserved_tr_code_and_orphan_detail_record_fail(self):
        bad = "4" + prop(1)[1:]
        self.assertEqual(run(make([holder(), bad])).status()["FILE-TRCODE"], "FAIL")
        self.assertEqual(run(make([holder(), propadd(1), prop(1)])).status()["FILE-STRUCTURE"], "FAIL")
        self.assertEqual(run(make([holder(), prop(1), propadd(2)])).status()["FILE-STRUCTURE"], "FAIL")

    def test_property_sequence_must_start_at_one_and_rise_by_one(self):
        self.assertEqual(run(make([holder(), prop(1), prop(3)])).status()["SEQ-PROPERTY"], "FAIL")
        self.assertEqual(run(make([holder(), prop(2)])).status()["SEQ-PROPERTY"], "FAIL")


class FormatTests(unittest.TestCase):
    def status(self, check, *records, **kw):
        return run(make([holder()] + list(records)), **kw).status()[check]

    def test_space_filled_share_field_fails(self):
        self.assertEqual(self.status("FMT-NUMERIC", prop(1, PROP_REM_SHARES="")), "FAIL")

    def test_name_punctuation_and_lower_case_fail(self):
        self.assertEqual(self.status("FMT-NAME", prop(1, PROP_OWNER_NAME_LAST="O'SAMPLE")), "FAIL")
        self.assertEqual(self.status("FMT-NAME", prop(1, PROP_OWNER_NAME_LAST="SMITH-JONES")), "FAIL")
        self.assertEqual(self.status("FMT-NAME", prop(1, PROP_OWNER_NAME_LAST="Sample")), "FAIL")
        self.assertEqual(self.status("FMT-NAME", prop(1, PROP_OWNER_NAME_LAST="A & B SUPPLY", PROP_NAME_ID="C",
                                                      PROP_OWNER_NAME_FIRST="")), "PASS")

    def test_the_must_be_moved_to_the_end(self):
        business = dict(PROP_NAME_ID="C", PROP_OWNER_NAME_FIRST="")
        self.assertEqual(self.status("NAME-THE", prop(1, PROP_OWNER_NAME_LAST="THE SAMPLE COMPANY", **business)), "FAIL")
        self.assertEqual(self.status("NAME-THE", prop(1, PROP_OWNER_NAME_LAST="SAMPLE COMPANY THE", **business)), "PASS")
        self.assertEqual(self.status("NAME-THE", prop(1, PROP_OWNER_NAME_LAST="DBA THE SAMPLE COMPANY", **business)), "WARN")
        chk = run(make([holder(HOLDER_NAME="THE EXAMPLE HOLDINGS INC"), prop(1)]))
        self.assertEqual(chk.status()["NAME-THE"], "FAIL")

    def test_the_must_not_be_written_to_the_prefix_field(self):
        parsed = prop(1, PROP_OWNER_NAME_LAST="SAMPLE COMPANY", PROP_OWNER_NAME_PREFIX="THE", PROP_NAME_ID="C",
                      PROP_OWNER_NAME_FIRST="")
        self.assertEqual(self.status("NAME-THE", parsed), "FAIL")
        self.assertEqual(self.status("NAME-THE", prop(1, PROP_OWNER_NAME_PREFIX="DR")), "PASS")
        extra = propadd(1, PADD_OWNER_NAME_LAST="SAMPLE COMPANY", PADD_OWNER_NAME_PREFIX="THE", PADD_NAME_ID="C")
        self.assertEqual(self.status("NAME-THE", prop(1), extra), "FAIL")

    def test_individual_name_shape_is_reported(self):
        self.assertEqual(self.status("NAME-SHAPE", prop(1, PROP_OWNER_NAME_FIRST="")), "WARN")
        self.assertEqual(self.status("NAME-SHAPE", prop(1, PROP_OWNER_NAME_LAST="ALEX Q SAMPLE", PROP_OWNER_NAME_FIRST="")), "WARN")
        self.assertEqual(self.status("NAME-SHAPE", prop(1, PROP_OWNER_NAME_LAST="SAMPLE SUPPLY", PROP_OWNER_NAME_FIRST="",
                                                        PROP_NAME_ID="C")), "PASS")

    def test_zero_dates_warn_when_optional_and_fail_when_required(self):
        zeros = dict(CCYY="0000", MM="00", DD="00")
        for optional in ("PROP_EN_TRANS_DATE", "PROP_OWNER_DOB"):
            fields = {"%s_%s" % (optional, part): value for part, value in zeros.items()}
            self.assertEqual(self.status("FMT-DATE", prop(1, **fields)), "WARN", optional)
        required = {"PROP_ST_TRANS_DATE_%s" % part: value for part, value in zeros.items()}
        self.assertEqual(self.status("FMT-DATE", prop(1, **required)), "FAIL")
        opened = {"TANG_OPENED_DATE_%s" % part: value for part, value in zeros.items()}
        self.assertEqual(self.status("FMT-DATE", prop(1, PROP_PROPERTY_TYPE="SD01"), tangible(1, **opened)), "FAIL")
        chk = run(make([holder(HOLDER_INC_DATE_CCYY="0000", HOLDER_INC_DATE_MM="00", HOLDER_INC_DATE_DD="00"), prop(1)]))
        self.assertEqual(chk.status()["FMT-DATE"], "WARN")

    def test_dates_are_valid_or_blank(self):
        self.assertEqual(self.status("FMT-DATE", prop(1, PROP_ST_TRANS_DATE_MM="02", PROP_ST_TRANS_DATE_DD="30")), "FAIL")
        self.assertEqual(self.status("FMT-DATE", prop(1, PROP_ST_TRANS_DATE_CCYY="", PROP_ST_TRANS_DATE_MM="",
                                                      PROP_ST_TRANS_DATE_DD="")), "FAIL")
        self.assertEqual(self.status("FMT-DATE", prop(1, PROP_OWNER_DOB_CCYY="1970", PROP_OWNER_DOB_MM="02",
                                                      PROP_OWNER_DOB_DD="29")), "FAIL")
        self.assertEqual(self.status("FMT-DATE", prop(1, PROP_OWNER_DOB_CCYY="1972", PROP_OWNER_DOB_MM="02",
                                                      PROP_OWNER_DOB_DD="29")), "PASS")

    def test_zip_plus_four(self):
        self.assertEqual(self.status("FMT-ZIP", prop(1, PROP_OWNER_ZIP="44601-493")), "FAIL")
        self.assertEqual(self.status("FMT-ZIP", prop(1, PROP_OWNER_ZIP="446010000")), "FAIL")
        self.assertEqual(self.status("FMT-ZIP", prop(1, PROP_OWNER_ZIP="4460")), "FAIL")
        self.assertEqual(self.status("FMT-ZIP", prop(1, PROP_OWNER_ZIP="446014936")), "PASS")
        self.assertEqual(self.status("FMT-ZIP", prop(1, PROP_OWNER_ZIP="K1A0B1", PROP_OWNER_STATE="",
                                                     PROP_OWNER_COUNTRY="CAN")), "PASS")

    def test_state_and_country_codes(self):
        self.assertEqual(self.status("FMT-STATE", prop(1, PROP_OWNER_STATE="ZZ")), "FAIL")
        self.assertEqual(self.status("FMT-COUNTRY", prop(1, PROP_OWNER_COUNTRY="US")), "FAIL")
        self.assertEqual(self.status("FMT-COUNTRY", prop(1, PROP_OWNER_COUNTRY="XXX")), "WARN")

    def test_tax_id_format_and_optional_requirement(self):
        self.assertEqual(self.status("FMT-TIN", prop(1, PROP_OWNER_TAXID="12-345678")), "FAIL")
        self.assertEqual(self.status("FMT-TIN", prop(1, PROP_OWNER_TAXID="12345")), "FAIL")
        self.assertEqual(self.status("FMT-TIN", prop(1, PROP_OWNER_TAXID="000000000")), "WARN")
        self.assertEqual(self.status("FMT-TIN", prop(1, PROP_OWNER_TAXID="")), "PASS")
        self.assertEqual(self.status("FMT-TIN", prop(1, PROP_PROPERTY_TYPE="MS01"), require_tin=["MS01"]), "FAIL")

    def test_output_never_echoes_names_or_tax_ids(self):
        chk = run(make([holder(), prop(1, PROP_OWNER_NAME_LAST="O'SECRETNAME", PROP_OWNER_TAXID="98765432X")]))
        text = chk.render(50)
        self.assertNotIn("SECRETNAME", text)
        self.assertNotIn("98765432", text)

    def test_unknown_must_not_be_written_into_address_fields(self):
        self.assertEqual(self.status("PROP-FIELDS", prop(1, PROP_OWNER_ADDRESS1="ADDRESS UNKNOWN")), "FAIL")


class ReportTypeTests(unittest.TestCase):
    def test_test_file_type_t_is_accepted_but_not_in_production(self):
        data = make([holder(HOLDER_RPT_TYPE="T"), prop(1)])
        chk = run(data)
        self.assertEqual(chk.status()["HOLDER-RPT-TYPE"], "PASS")
        self.assertTrue(any(f.check == "HOLDER-RPT-TYPE" and f.sev == "INFO" for f in chk.findings))
        self.assertEqual(run(data, production=True).status()["HOLDER-RPT-TYPE"], "FAIL")
        self.assertEqual(run(make([holder(HOLDER_RPT_TYPE="X"), prop(1)])).status()["HOLDER-RPT-TYPE"], "FAIL")

    def test_remitted_is_zero_on_type_a_and_the_formula_elsewhere(self):
        zero = prop(1, PROP_AMOUNT_REMITTED=0)
        self.assertEqual(run(make([holder(HOLDER_RPT_TYPE="A"), zero])).status()["PROP-MATH"], "PASS")
        self.assertEqual(run(make([holder(HOLDER_RPT_TYPE="A"), prop(1)])).status()["PROP-MATH"], "WARN")
        self.assertEqual(run(make([holder(HOLDER_RPT_TYPE="A"), prop(1, PROP_AMOUNT_REMITTED=5)])).status()["PROP-MATH"], "FAIL")
        self.assertEqual(run(make([holder(HOLDER_RPT_TYPE="R"), zero])).status()["PROP-MATH"], "FAIL")

    def test_advertised_and_adjustment_codes(self):
        bad = prop(1, PROP_DEDUCTION_AMOUNT=500)
        self.assertEqual(run(make([holder(), bad])).status()["PROP-MATH"], "FAIL")
        ok = prop(1, PROP_DEDUCTION_AMOUNT=500, PROP_DEDUCTION_TYPE="SW", PROP_AMOUNT_ADVERTISED=12000, PROP_AMOUNT_REMITTED=12000)
        chk = run(make([holder(), ok]))
        self.assertEqual((chk.status()["PROP-MATH"], chk.status()["PROP-ADJ-CODES"]), ("PASS", "PASS"))
        missing = prop(1, PROP_DEDUCTION_AMOUNT=500, PROP_AMOUNT_ADVERTISED=12000, PROP_AMOUNT_REMITTED=12000)
        self.assertEqual(run(make([holder(), missing])).status()["PROP-ADJ-CODES"], "FAIL")


class SummaryCountTests(unittest.TestCase):
    """The regression tests from the SUMM-NBR-OF-RECORDS rule: one of each record type."""

    def test_all_records_states_count_six(self):
        self.assertEqual(run(make(one_of_each(), count=6), state="HI").status()["SUM-COUNT"], "PASS")
        self.assertEqual(run(make(one_of_each(), count=4), state="HI").status()["SUM-COUNT"], "FAIL")
        self.assertEqual(run(make(one_of_each(), count=6), state="OH").status()["SUM-COUNT"], "PASS")

    def test_california_and_florida_count_four(self):
        for state in ("CA", "FL"):
            self.assertEqual(run(make(one_of_each(), count=4), state=state).status()["SUM-COUNT"], "PASS")
            self.assertEqual(run(make(one_of_each(), count=6), state=state).status()["SUM-COUNT"], "FAIL")

    def test_texas_must_not_carry_tangible_records(self):
        self.assertEqual(run(make(one_of_each(), count=6), state="TX").status()["STATE-SUPPRESS"], "FAIL")
        without = one_of_each()[:-1]
        chk = run(make(without, count=5), state="TX")
        self.assertEqual((chk.status()["STATE-SUPPRESS"], chk.status()["SUM-COUNT"]), ("PASS", "PASS"))

    def test_dc_pr_and_vi_take_the_inferred_all_records_default(self):
        for state in ("DC", "PR", "VI"):
            chk = run(make(one_of_each(), count=6), state=state)
            self.assertEqual(chk.status()["SUM-COUNT"], "PASS")
            self.assertTrue(any(f.check == "SUM-COUNT" and "Inferred" in f.msg for f in chk.findings))
            self.assertEqual(run(make(one_of_each(), count=4), state=state).status()["SUM-COUNT"], "FAIL")

    def test_a_jurisdiction_with_no_rule_warns_instead_of_guessing(self):
        state = "GU"
        self.assertNotIn(state, RULES)
        self.assertEqual(run(make(one_of_each(), count=6), state=state).status()["SUM-COUNT"], "WARN")
        self.assertEqual(run(make(one_of_each(), count=4), state=state).status()["SUM-COUNT"], "WARN")
        self.assertEqual(run(make(one_of_each(), count=5), state=state).status()["SUM-COUNT"], "FAIL")
        self.assertEqual(run(make([holder(), prop(1)]), state=state).status()["SUM-COUNT"], "PASS")

    def test_totals_and_negative_report(self):
        data = make([holder(), prop(1)], SUMM_AMOUNT_REPORTED=1)
        self.assertEqual(run(data).status()["SUM-TOTALS"], "FAIL")
        self.assertEqual(run(make([holder()], SUMM_NEGATIVE_REPORT="Y")).status()["SUM-NEGATIVE"], "PASS")
        self.assertEqual(run(make([holder()])).status()["SUM-NEGATIVE"], "WARN")
        self.assertEqual(run(make([holder(), prop(1)], SUMM_NEGATIVE_REPORT="Y")).status()["SUM-NEGATIVE"], "FAIL")

    def test_cover_sheet_figures(self):
        data = make([holder(), prop(1)])
        self.assertEqual(run(data, cover={"properties": 1, "reported": 12500}).status()["COVER"], "PASS")
        self.assertEqual(run(data, cover={"properties": 2}).status()["COVER"], "FAIL")
        self.assertEqual(run(data).status()["COVER"], "SKIP")


class CodeTests(unittest.TestCase):
    TABLE = {("IL", "RELATIONSHIP"): {"A": ("ALLOW", ""), "P": ("ALLOW", ""), "X": ("BLOCK", "retired")},
             ("IL", "PROPERTY"): {"MS08": ("ALLOW", ""), "IN01": ("WARN", "review pending")}}

    def rel(self, code, **kw):
        return run(make([holder(), prop(1, PROP_RELATIONSHIP_CODE=code)]), **kw).status()["CODE-RELATIONSHIP"]

    def test_without_a_state_table_non_national_codes_are_warned_not_failed(self):
        self.assertEqual(self.rel("SO", state="IL"), "PASS")
        self.assertEqual(self.rel("A", state="IL"), "WARN")
        self.assertEqual(self.rel("", state="IL"), "FAIL")

    def test_state_table_decides_when_supplied(self):
        self.assertEqual(self.rel("A", state="IL", state_codes=self.TABLE), "PASS")
        self.assertEqual(self.rel("X", state="IL", state_codes=self.TABLE), "FAIL")
        self.assertEqual(self.rel("SO", state="IL", state_codes=self.TABLE), "FAIL")
        chk = run(make([holder(), prop(1, PROP_PROPERTY_TYPE="IN01", PROP_RELATIONSHIP_CODE="P")]),
                  state="IL", state_codes=self.TABLE)
        self.assertEqual((chk.status()["CODE-PROPERTY"], chk.status()["CODE-RELATIONSHIP"]), ("WARN", "PASS"))

    def test_state_missing_from_the_table_falls_back_to_national(self):
        self.assertEqual(self.rel("SO", state="OH", state_codes=self.TABLE), "PASS")
        self.assertEqual(self.rel("A", state="OH", state_codes=self.TABLE), "WARN")

    def test_csv_loader(self):
        path = os.path.join(HERE, "state_codes.example.csv")
        table = nc.load_state_codes(path)
        self.assertTrue(all(status in ("ALLOW", "WARN", "BLOCK") for codes in table.values() for status, _ in codes.values()))
        self.assertTrue(table)


class AggregateTests(unittest.TestCase):
    def agg(self, state, *records):
        return run(make([holder()] + list(records)), state=state)

    def test_states_without_aggregation_fail(self):
        for state in ("NV", "ID", "NE"):
            self.assertEqual(self.agg(state, aggregate(1)).status()["AGG-RULES"], "FAIL")
        self.assertEqual(self.agg("OR", aggregate(1)).status()["AGG-RULES"], "WARN")
        self.assertEqual(self.agg("PR", aggregate(1)).status()["AGG-RULES"], "WARN")

    def test_amount_is_judged_against_the_item_count_in_the_description(self):
        self.assertEqual(self.agg("OH", aggregate(1, 100000, PROP_DESCRIPTION="25-AC01")).status()["AGG-RULES"], "PASS")
        self.assertEqual(self.agg("OH", aggregate(1, 100000, PROP_DESCRIPTION="15-AC01")).status()["AGG-RULES"], "FAIL")
        self.assertEqual(self.agg("OH", aggregate(1, 100000, PROP_DESCRIPTION="15-AC01, 10-AC02")).status()["AGG-RULES"], "PASS")
        self.assertEqual(self.agg("IL", aggregate(1, 100000, PROP_DESCRIPTION="25-AC01")).status()["AGG-RULES"], "FAIL")

    def test_blank_description_and_non_aggregate_code_are_warned(self):
        chk = self.agg("OH", aggregate(1, 100000, PROP_DESCRIPTION="", PROP_PROPERTY_TYPE="AC01"))
        self.assertEqual(chk.status()["AGG-RULES"], "WARN")
        messages = " ".join(f.msg for f in chk.findings if f.check == "AGG-RULES")
        self.assertIn("blank", messages)
        self.assertIn("AC99", messages)
        self.assertIn("at least 20 items", messages)

    def test_aggregate_comes_first_within_its_property_type(self):
        late = [prop(1, PROP_PROPERTY_TYPE="AC99", PROP_OWNER_TYPE_CODE="OT"), aggregate(2)]
        self.assertEqual(self.agg("OH", *late).status()["AGG-RULES"], "WARN")

    def test_securities_cannot_be_aggregated_in_ny_and_nc(self):
        for state in ("NY", "NC"):
            rec = aggregate(1, 1000, PROP_PROPERTY_TYPE="SC99", PROP_DESCRIPTION="5-SC01")
            self.assertEqual(self.agg(state, rec).status()["AGG-RULES"], "FAIL")

    def test_aggregate_name_and_owner_type_go_together(self):
        self.assertEqual(self.agg("OH", prop(1, PROP_OWNER_TYPE_CODE="AP")).status()["PROP-FIELDS"], "FAIL")


if __name__ == "__main__":
    unittest.main()
