"""Document numbering per company without a site: the document prefix, the series a document type numbers by, the rows
of the settings and the number ranges of customers and suppliers."""

import pytest

from erp_germany import numbering_rules as rules


class TestPrefix:
	@pytest.mark.parametrize("prefix", ["", None, "MG-", "MG", "2027/", "A_B-C", "ABCDEFGHIJKL"])
	def test_a_valid_prefix(self, prefix):
		assert rules.check_prefix(prefix) == []

	@pytest.mark.parametrize("prefix", ["-MG", "MG RE", "ABCDEFGHIJKLM", "MG.", "Ä-"])
	def test_an_invalid_prefix(self, prefix):
		assert rules.check_prefix(prefix)[0].args == (prefix,)

	def test_the_prefix_falls_back_to_the_abbreviation(self):
		assert rules.prefix_for("MG-", "MG") == "MG-"
		assert rules.prefix_for("", "MG") == "MG-"
		assert rules.prefix_for(None, None) == ""


class TestSeries:
	def test_the_default_of_the_naming_series(self):
		assert (
			rules.propose_series("Sales Invoice", "ACC-SINV-.YYYY.-", "naming_series:") == "ACC-SINV-.YYYY.-"
		)

	def test_a_naming_series_loses_its_counter(self):
		assert rules.propose_series("Journal Entry", "ACC-JV-.YYYY.-.#####", None) == "ACC-JV-.YYYY.-"

	def test_a_format_pattern_becomes_a_dot_pattern(self):
		assert (
			rules.propose_series("Asset Movement", None, "format:ACC-ASM-{YYYY}-{#####}") == "ACC-ASM-.YYYY.-"
		)

	def test_a_dot_autoname(self):
		assert rules.propose_series("Accountant Export", "", "ACC-EXP-.YYYY.-.#####") == "ACC-EXP-.YYYY.-"

	@pytest.mark.parametrize("autoname", [None, "hash", "field:title", "naming_series:", "Prompt", "#####"])
	def test_without_a_pattern_the_initials(self, autoname):
		assert rules.propose_series("Annual VAT Return", None, autoname) == "AVR-.YYYY.-"

	def test_the_rule_prefix_puts_the_company_prefix_first(self):
		assert rules.rule_prefix("SINV-.YYYY.-") == ".DOCPREFIX.SINV-.YYYY.-"

	def test_the_name_a_rule_gave_splits_into_prefix_and_counter(self):
		assert rules.split_name("MG-SINV-2027-00042", 13, 5) == ("MG-SINV-2027-", 42)
		assert rules.split_name("MG-SINV-2027-100000", 13, 5) == ("MG-SINV-2027-", 100000)
		assert rules.split_name("MG-SINV-2027-00042-1", 13, 5) == (None, 0)
		assert rules.split_name("MG-SINV-2027-042", 13, 5) == (None, 0)


class TestRows:
	def test_clean_rows(self):
		rows = [
			{"document_type": "Sales Invoice", "series": "SINV-.YYYY.-", "digits": 5},
			{"document_type": "Journal Entry", "series": "JV-.YYYY.-", "digits": 3},
		]
		assert rules.check_rows(rows) == []

	def test_broken_rows(self):
		rows = [
			{"document_type": "Sales Invoice", "series": "SINV-.#####", "digits": 5},
			{"document_type": "Sales Invoice", "series": " ", "digits": 2},
			{"document_type": "Journal Entry", "series": ".DOCPREFIX.JV-", "digits": 11},
		]
		assert [
			(problem.message.split(":")[1].split()[1], problem.args[0]) for problem in rules.check_rows(rows)
		] == [
			("series", 1),
			("is", 2),
			("needs", 2),
			("needs", 2),
			("series", 3),
			("needs", 3),
		]


class TestRanges:
	def test_disabled_ranges_are_not_checked(self):
		assert rules.check_ranges({"customer_from": 0}) == []

	def test_the_usual_debtor_and_creditor_ranges(self):
		settings = {
			"number_customers": 1,
			"customer_from": 10000,
			"customer_to": 69999,
			"number_suppliers": 1,
			"supplier_from": 70000,
			"supplier_to": 99999,
		}
		assert rules.check_ranges(settings) == []

	def test_a_range_must_run_upwards_from_a_positive_number(self):
		problems = rules.check_ranges({"number_customers": 1, "customer_from": 5, "customer_to": 5})
		assert [problem.args for problem in problems] == [("Customer",)]
		assert rules.check_ranges({"number_suppliers": 1, "supplier_from": 0, "supplier_to": 9})[0].args == (
			"Supplier",
		)

	def test_the_ranges_must_not_overlap(self):
		settings = {
			"number_customers": 1,
			"customer_from": 10000,
			"customer_to": 70000,
			"number_suppliers": 1,
			"supplier_from": 70000,
			"supplier_to": 99999,
		}
		assert [problem.message for problem in rules.check_ranges(settings)] == [
			"The ranges of customer and supplier numbers overlap."
		]

	def test_the_highest_number_in_use(self):
		names = ["10041", "Muster GmbH", "70001", "9999", "10007", ""]
		assert rules.highest_in_range(names, 10000, 69999) == 10041
		assert rules.highest_in_range(["Muster"], 10000, 69999) is None

	def test_the_counter_stands_on_the_last_number_given(self):
		assert rules.counter_for(10000, None) == 9999
		assert rules.counter_for(10000, 10041) == 10041


class TestCompanyField:
	def test_the_document_prefix_follows_the_last_identity_field(self):
		section, field = rules.company_fields("tax_regimes", "ERP-Germany")
		assert (section["insert_after"], field["insert_after"]) == ("tax_regimes", "numbering_section")
		assert field["fieldname"] == "document_prefix" and field["module"] == "ERP-Germany"
