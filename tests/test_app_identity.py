"""The legal and tax identity of a company without a site: periods, the checks before saving, the selection on a day,
the particulars for business letters and the fields on Company. Every date is fixed; nothing depends on today."""

import itertools
import random
from datetime import date, timedelta

import pytest

from erp_germany import identity_fields as fields
from erp_germany import identity_rules as rules
from erp_germany import legal_block
from erp_germany.periods import Period, change_days, overlapping_pairs, valid_between, valid_on

D = date
START = D(2026, 1, 1)


def officer(name, role=fields.MANAGING_DIRECTOR, start=START, end=None):
	return {"officer_name": name, "role": role, "from_date": start, "to_date": end}


def registration(kind=fields.TAX_NUMBER, number="97/815/08154", start=START, end=None, **more):
	row = {"kind": kind, "number": number, "valid_from": start, "valid_to": end}
	if kind == fields.TAX_NUMBER:
		row.setdefault("state", "Berlin")
	row.update(more)
	return row


class TestPeriods:
	def test_both_days_count(self):
		span = Period(D(2026, 1, 1), D(2026, 12, 31))
		assert span.covers(D(2026, 1, 1)) and span.covers(D(2026, 12, 31))
		assert not span.covers(D(2025, 12, 31)) and not span.covers(D(2027, 1, 1))

	def test_an_open_end_holds_without_limit(self):
		assert Period(D(2026, 1, 1)).covers(D(2099, 1, 1))

	def test_periods_overlap_when_they_share_a_day(self):
		assert Period(D(2026, 1, 1), D(2026, 6, 30)).overlaps(Period(D(2026, 6, 30)))
		assert not Period(D(2026, 1, 1), D(2026, 6, 29)).overlaps(Period(D(2026, 6, 30)))

	def test_a_reversed_period(self):
		assert Period(D(2026, 2, 1), D(2026, 1, 31)).is_reversed()
		assert not Period(D(2026, 2, 1)).is_reversed()

	def test_valid_on_keeps_the_order_and_skips_rows_without_a_start(self):
		rows = [officer("B"), {"officer_name": "X", "from_date": None}, officer("A")]
		assert [row["officer_name"] for row in valid_on(rows, D(2026, 3, 1), rules.TERM)] == ["B", "A"]

	def test_valid_between_keeps_rows_that_share_a_day_with_the_range(self):
		rows = [
			{"name": "before", "from_date": D(2025, 1, 1), "to_date": D(2025, 12, 31)},
			{"name": "last day", "from_date": D(2026, 6, 30), "to_date": None},
			{"name": "first day", "from_date": D(2025, 1, 1), "to_date": D(2026, 1, 1)},
			{"name": "no start", "from_date": None},
		]
		found = valid_between(rows, D(2026, 1, 1), D(2026, 6, 30), rules.TERM)
		assert [row["name"] for row in found] == ["last day", "first day"]

	def test_overlapping_pairs_ignore_rows_without_a_start(self):
		rows = [officer("A"), {"officer_name": "A", "role": fields.MANAGING_DIRECTOR, "from_date": None}]
		assert overlapping_pairs(rows, rules.TERM, lambda row: row["officer_name"]) == []

	def test_change_days(self):
		rows = [officer("A", start=D(2026, 7, 1)), officer("B"), officer("C"), {"from_date": None}]
		assert change_days(rows, rules.TERM) == [D(2026, 1, 1), D(2026, 7, 1)]


class TestChecks:
	def test_a_clean_identity_has_no_problem(self):
		tables = {
			"officers": [
				officer("Erika Mustermann", end=D(2026, 6, 30)),
				officer("erika  mustermann", start=D(2026, 7, 1)),
			],
			"shareholders": [
				{"shareholder_name": "Muster Holding GmbH", "percent": 60, "from_date": D(2026, 1, 1)},
				{"shareholder_name": "Erika Mustermann", "percent": 40, "from_date": D(2026, 1, 1)},
			],
			"establishments": [{"municipality_key": "11000000", "from_date": D(2026, 1, 1)}],
			"tax_registrations": [
				registration(scope="VAT"),
				registration(scope="Income and Trade Taxes"),
				registration(fields.ECONOMIC_ID, "DE136695976-00001"),
			],
			"tax_regimes": [
				{"from_date": D(2026, 1, 1), "to_date": D(2026, 12, 31), "small_business": True},
				{"from_date": D(2027, 1, 1)},
			],
		}
		assert rules.check_company("DE136695976", tables, {}) == []

	def test_the_same_person_in_the_same_function_twice_at_once(self):
		problems = rules.check_periods(
			{"officers": [officer("Erika Mustermann"), officer(" ERIKA Mustermann")]}
		)
		assert problems == [
			rules.Problem("Rows {0} and {1} of {2} overlap in time.", (1, 2, "Managing Directors and Boards"))
		]

	def test_the_same_person_in_two_functions_is_fine(self):
		rows = [officer("Erika Mustermann"), officer("Erika Mustermann", fields.SUPERVISORY_CHAIR)]
		assert rules.check_periods({"officers": rows}) == []

	def test_an_end_before_the_start(self):
		problems = rules.check_periods(
			{"tax_regimes": [{"from_date": D(2026, 2, 1), "to_date": D(2026, 1, 1)}]}
		)
		assert problems[0] == rules.Problem(
			"Row {0} of {1}: the end lies before the start.", (1, "Tax Regime")
		)

	def test_tax_regimes_never_overlap(self):
		rows = [{"from_date": D(2026, 1, 1)}, {"from_date": D(2027, 1, 1), "small_business": True}]
		assert len(rules.check_periods({"tax_regimes": rows})) == 1

	def test_a_steuernummer_for_all_taxes_clashes_with_any_scope(self):
		rows = [registration(), registration(scope="VAT")]
		assert len(rules.check_periods({"tax_registrations": rows})) == 1

	def test_registrations_of_different_kinds_or_countries_do_not_clash(self):
		rows = [
			registration(),
			registration(fields.ECONOMIC_ID, "DE136695976"),
			registration(fields.FOREIGN_VAT_ID, "ATU12345678", country="Austria"),
			registration(fields.FOREIGN_VAT_ID, "FR12345678901", country="France"),
		]
		assert rules.check_periods({"tax_registrations": rows}) == []

	def test_shares_above_100_percent_on_a_day(self):
		rows = [
			{"shareholder_name": "A", "percent": 60, "from_date": D(2026, 1, 1)},
			{"shareholder_name": "B", "percent": 50, "from_date": D(2026, 7, 1)},
		]
		assert rules.check_shares(rows) == [
			rules.Problem("On {0} the shares add up to {1} percent, more than 100.", (D(2026, 7, 1), 110.0))
		]

	def test_a_steuernummer_needs_its_state_unless_in_the_13_digit_form(self):
		rows = [
			registration(state=None),
			registration(number="9198081508152"),
			registration(number="9198081508152", state=None),
			registration(number="12", state=None),
			registration(number="8815081508154", state=None),
		]
		assert [problem.message for problem in rules.check_registrations(rows, {})] == [
			rules.NEEDS_STATE,
			rules.NOT_OF_STATE,
			rules.NEEDS_STATE,
			rules.NO_TAX_NUMBER,
		]

	def test_formal_checks_refuse_and_a_check_digit_warns(self):
		rows = [
			registration(number="97/000/08154"),
			registration(number="5400081500009", state=None),
			registration(number="97/815/08155"),
		]
		found = [(problem.message, problem.warning) for problem in rules.check_registrations(rows, {})]
		assert found == [
			(rules.FORMAL["district"], False),
			(rules.FORMAL["personal number"], False),
			(rules.CHECK_DIGIT, True),
		]

	def test_an_economic_id_and_a_foreign_vat_id_are_checked(self):
		rows = [
			registration(fields.ECONOMIC_ID, "DE136695975"),
			registration(fields.FOREIGN_VAT_ID, "ATU12345678"),
			registration(fields.FOREIGN_VAT_ID, "FR12345678901", country="Austria"),
			registration(fields.FOREIGN_VAT_ID, "ATU12345678", country="Austria"),
		]
		problems = rules.check_registrations(rows, {"Austria": "AT"})
		assert [problem.args[0] for problem in problems] == [1, 2, 3]

	def test_the_identifiers_of_shareholders_and_establishments(self):
		shareholders = [
			{"tax_id_number": "12345678901", "economic_id": "DE1", "tax_number": "97/815/08154"},
			{"tax_number": "97/815/08154", "tax_number_state": "Berlin", "tax_id_number": "02476291358"},
			{"tax_id_number": "86095742718", "economic_id": "DE136695975-00001"},
		]
		problems = rules.check_people(shareholders, [{"municipality_key": "1100000"}])
		assert [(problem.message, problem.args[0], problem.warning) for problem in problems] == [
			(rules.TAX_ID_FORMAT, 1, False),
			(rules.ECONOMIC_FORMAT, 1, False),
			(rules.NEEDS_STATE, 1, False),
			(rules.TEST_TAX_ID, 2, True),
			(rules.CHECK_DIGIT, 3, True),
			(rules.CHECK_DIGIT, 3, True),
			("Row {0} of {1}: the Amtlicher Gemeindeschlüssel has eight digits.", 1, False),
		]

	def test_a_valid_identification_number(self):
		assert rules.check_tax_id_number("86095742719", 1, "Shareholders") == []

	def test_economic_ids_with_the_wrong_form_refuse(self):
		rows = [
			registration(fields.ECONOMIC_ID, "DE136695975"),
			registration(fields.ECONOMIC_ID, "DE1"),
			registration(None, "anything"),
		]
		assert [problem.warning for problem in rules.check_registrations(rows, {})] == [True, False]

	def test_several_steuernummern_at_different_tax_offices(self):
		rows = [
			registration(scope="VAT"),
			registration(number="2293081508150", state=None, scope="VAT"),
			registration(number="1197081508154", state=None, scope="VAT", tax_office="other"),
		]
		assert [problem.args[:2] for problem in rules.check_periods({"tax_registrations": rows})] == [(1, 3)]

	def test_a_steuernummer_without_its_form_clashes_by_the_tax_office_named(self):
		rows = [
			registration(number="x", state=None, tax_office="Finanzamt Musterstadt"),
			registration(number="y", state=None, tax_office="finanzamt  musterstadt"),
			registration(number="z", state=None, tax_office="Finanzamt Beispielstadt"),
		]
		assert [problem.args[:2] for problem in rules.check_periods({"tax_registrations": rows})] == [(1, 2)]

	def test_several_economic_ids_differ_in_their_suffix(self):
		rows = [
			registration(fields.ECONOMIC_ID, "DE136695976-00001"),
			registration(fields.ECONOMIC_ID, "DE136695976-00002"),
			registration(fields.ECONOMIC_ID, "DE 136695976-00001"),
		]
		assert [problem.args[:2] for problem in rules.check_periods({"tax_registrations": rows})] == [(1, 3)]

	def test_a_partner_that_is_a_company_names_its_seat(self):
		rows = [
			{"officer_kind": fields.FIRM, "firm_registered_office": " "},
			{"officer_kind": fields.FIRM, "firm_registered_office": "Musterstadt"},
			{"officer_kind": fields.NATURAL_PERSON},
		]
		assert [problem.args[0] for problem in rules.check_officers(rows)] == [1]

	def test_what_looks_like_a_vat_id(self):
		assert rules.looks_like_vat_id("DE136695976")
		assert rules.looks_like_vat_id("ATU12345678")
		assert rules.looks_like_vat_id("CHE-123.456.789")
		assert not rules.looks_like_vat_id("21/815/08150")
		assert not rules.looks_like_vat_id("DEABCDEFG")
		assert not rules.looks_like_vat_id(None)

	def test_a_german_vat_id_in_tax_id(self):
		(warning,) = rules.check_vat_id("DE136695975")
		assert (warning.args, warning.warning) == (("DE136695975",), True)
		(problem,) = rules.check_vat_id("DE13669597")
		assert problem == rules.Problem("{0} is no German VAT ID (DE and nine digits).", ("DE13669597",))
		assert rules.check_vat_id("de 136 695 976") == []
		assert rules.check_vat_id("21/815/08150") == []
		assert rules.check_vat_id(None) == []


class TestDerived:
	def test_a_steuernummer_gets_its_elster_form(self):
		assert rules.derive_registration(registration()) == {
			"elster_number": "1197081508154",
			"tax_office_number": "1197",
		}

	def test_a_13_digit_form_without_state_tells_the_state(self):
		assert rules.derive_registration(registration(number="1096081508187", state=None)) == {
			"elster_number": "1096081508187",
			"tax_office_number": "1096",
			"state": "Saarland",
		}

	def test_other_kinds_and_wrong_numbers_get_nothing(self):
		empty = {"elster_number": "", "tax_office_number": ""}
		assert rules.derive_registration(registration(fields.ECONOMIC_ID, "DE136695976")) == empty
		assert rules.derive_registration(registration(number="1")) == empty


class TestOnADay:
	def test_officers_on_a_day_and_by_role(self):
		rows = [
			officer("Erika Mustermann", end=D(2026, 6, 30)),
			officer("Max Mustermann", start=D(2026, 7, 1)),
			officer("Moritz Muster", fields.SUPERVISORY_CHAIR),
		]
		names = [row["officer_name"] for row in rules.officers_on(rows, D(2026, 6, 30))]
		assert names == ["Erika Mustermann", "Moritz Muster"]
		chosen = rules.officers_on(rows, D(2026, 7, 1), [fields.MANAGING_DIRECTOR])
		assert [row["officer_name"] for row in chosen] == ["Max Mustermann"]

	def test_the_management_puts_the_chair_before_the_members(self):
		rows = [
			officer("B", fields.BOARD_MEMBER),
			officer("A", fields.BOARD_CHAIR),
			officer("S", fields.SUPERVISORY_CHAIR),
		]
		assert [row["officer_name"] for row in rules.managing_directors_on(rows, D(2026, 1, 1))] == ["A", "B"]

	def test_a_steuernummer_by_scope_falls_back_to_all_taxes(self):
		rows = [
			registration(number="1", scope="VAT"),
			registration(number="2"),
			registration(fields.ECONOMIC_ID, "DE136695976"),
		]
		day = D(2026, 5, 1)
		assert rules.registration_on(rows, fields.TAX_NUMBER, day, "VAT")["number"] == "1"
		assert rules.registration_on(rows, fields.TAX_NUMBER, day, "Wage Tax")["number"] == "2"
		assert rules.registration_on(rows, fields.TAX_NUMBER, day)["number"] == "2"
		assert rules.registration_on(rows, fields.ECONOMIC_ID, day)["number"] == "DE136695976"
		assert rules.registration_on(rows, fields.FOREIGN_VAT_ID, day) is None

	def test_without_a_row_for_all_taxes(self):
		rows = [registration(number="1", scope="VAT")]
		assert rules.registration_on(rows, fields.TAX_NUMBER, D(2026, 5, 1))["number"] == "1"
		assert rules.registration_on(rows, fields.TAX_NUMBER, D(2026, 5, 1), "Wage Tax") is None

	def test_the_regime_on_a_day(self):
		rows = [{"from_date": D(2026, 1, 1), "to_date": D(2026, 12, 31), "small_business": True}]
		assert rules.regime_on(rows, D(2026, 12, 31))["small_business"]
		assert rules.regime_on(rows, D(2027, 1, 1)) is None

	def test_the_regimes_of_a_range(self):
		rows = [
			{"from_date": D(2027, 1, 1), "to_date": None, "small_business": False},
			{"from_date": D(2025, 1, 1), "to_date": D(2025, 12, 31), "small_business": True},
			{"from_date": D(2026, 3, 1), "to_date": D(2026, 12, 31), "small_business": True},
		]
		found = rules.regimes_between(rows, D(2026, 1, 1), D(2027, 1, 31))
		assert [row["from_date"] for row in found] == [D(2026, 3, 1), D(2027, 1, 1)]
		assert rules.regime_on(found, D(2026, 2, 1)) is None
		assert rules.regime_on(found, D(2026, 3, 1))["small_business"] is True
		assert rules.regime_on(found, D(2027, 1, 31))["small_business"] is False
		assert rules.regimes_between(rows, D(2028, 1, 1), D(2028, 1, 1))[0]["from_date"] == D(2027, 1, 1)
		assert rules.regimes_between(rows[1:2], D(2026, 1, 1), D(2026, 12, 31)) == []

	def test_a_day_without_a_regime_is_unknown_not_false(self):
		rows = [{"from_date": D(2026, 1, 1), "to_date": D(2026, 12, 31), "small_business": False}]
		assert rules.small_business_on(rows, D(2026, 6, 1)) is False
		assert rules.small_business_on(rows, D(2027, 6, 1)) is None


GERMAN = {
	"Chair": "Vorsitz",
	"Registered office": "Sitz",
	"Register court": "Registergericht",
	"Managing director": "Geschäftsführer",
	"Managing directors": "Geschäftsführer",
	"Share capital": "Stammkapital",
	"Capital stock": "Grundkapital",
}


def money(amount):
	return f"{amount:,.2f} EUR".replace(",", "X").replace(".", ",").replace("X", ".")


class TestLegalBlock:
	def test_a_gmbh(self):
		identity = {
			"company_name": "Muster GmbH",
			"legal_form": "GmbH",
			"registered_office": "Musterstadt",
			"register_type": "HRB",
			"register_number": "12345",
			"register_court": "Musterstadt",
			"share_capital": 25000,
			"vat_id": "DE136695976",
		}
		officers = [officer("Erika Mustermann"), officer("Max Mustermann")]
		block = legal_block.build(
			identity, officers, "21/815/08150", lambda text: GERMAN.get(text, text), money
		)
		assert block["register"] == "HRB 12345"
		assert block["register_court"] == "Amtsgericht Musterstadt"
		assert block["managing_directors"] == ["Erika Mustermann", "Max Mustermann"]
		assert block["lines"] == [
			"Muster GmbH",
			"Sitz: Musterstadt",
			"Registergericht: Amtsgericht Musterstadt, HRB 12345",
			"Geschäftsführer: Erika Mustermann, Max Mustermann",
			"Stammkapital: 25.000,00 EUR",
			"VAT ID: DE136695976",
			"Tax number: 21/815/08150",
		]

	def test_an_ag_with_board_and_supervisory_chair_and_outstanding_contributions(self):
		identity = {
			"company_name": "Muster AG",
			"legal_form": "AG",
			"register_court": "Amtsgericht Musterstadt",
			"share_capital": 50000,
			"outstanding_contributions": 12500,
		}
		officers = [
			officer("Max Mustermann", fields.BOARD_MEMBER),
			officer("Erika Mustermann", fields.BOARD_CHAIR),
			officer("Moritz Muster", fields.SUPERVISORY_CHAIR),
		]
		block = legal_block.build(identity, officers, "", lambda text: text, money)
		assert block["executive_board"] == ["Erika Mustermann (Chair)", "Max Mustermann"]
		assert block["supervisory_board_chair"] == "Moritz Muster"
		assert block["lines"] == [
			"Muster AG",
			"Register court: Amtsgericht Musterstadt",
			"Executive board: Erika Mustermann (Chair), Max Mustermann",
			"Chair of the supervisory board: Moritz Muster",
			"Capital stock: 50.000,00 EUR, outstanding contributions 12.500,00 EUR",
		]

	def test_one_director_owners_partners_and_liquidators(self):
		officers = [
			officer("Erika Mustermann"),
			officer("Muster Verwaltungs GmbH", fields.LIABLE_PARTNER),
			officer("Max Mustermann", fields.LIQUIDATOR),
			officer("Moritz Muster", fields.OWNER),
		]
		block = legal_block.build({}, officers, "", lambda text: text, money)
		assert block["lines"] == [
			"Managing director: Erika Mustermann",
			"Personally liable partner: Muster Verwaltungs GmbH",
			"Liquidators: Max Mustermann",
			"Owner: Moritz Muster",
		]
		assert block["company_name"] == block["register"] == block["register_court"] == ""

	def test_a_partner_that_is_a_company_with_its_particulars(self):
		partner = officer("Muster Verwaltungs GmbH", fields.LIABLE_PARTNER) | {
			"officer_kind": fields.FIRM,
			"firm_registered_office": "Musterstadt",
			"firm_register_type": "HRB",
			"firm_register_number": "4711",
			"firm_register_court": "Musterstadt",
			"firm_managing_directors": "Erika Mustermann\n\nMax Mustermann\n",
		}
		block = legal_block.build(
			{"company_name": "Muster GmbH & Co. KG"}, [partner], "", lambda text: text, money
		)
		assert block["liable_partners"] == [
			"Muster Verwaltungs GmbH, registered office Musterstadt, Amtsgericht Musterstadt, HRB 4711, "
			"managing directors Erika Mustermann, Max Mustermann"
		]
		bare = partner | {
			"firm_registered_office": "",
			"firm_register_number": "",
			"firm_managing_directors": "",
		}
		assert (
			legal_block.partner(bare, lambda text: text)
			== "Muster Verwaltungs GmbH, Amtsgericht Musterstadt, HRB"
		)

	def test_another_legal_form_prints_as_entered(self):
		identity = {"legal_form": fields.OTHER_FORM, "legal_form_other": "Ltd."}
		assert legal_block.build(identity, [], "", lambda text: text, money)["legal_form"] == "Ltd."
		assert legal_block.legal_form({"legal_form": "GmbH", "legal_form_other": "x"}) == "GmbH"

	def test_a_court_written_as_text_finds_its_entry(self):
		courts = ["", "Berlin (Charlottenburg)", "Köln", "Kölner Land"]
		assert legal_block.match_court("Amtsgericht Köln", courts) == "Köln"
		assert (
			legal_block.match_court("  amtsgericht   berlin (charlottenburg) ", courts)
			== "Berlin (Charlottenburg)"
		)
		assert legal_block.match_court("Amtsgericht Atlantis", courts) is None
		assert legal_block.match_court("", courts) is None
		assert legal_block.match_court("Köln", ["Köln", "köln"]) is None

	def test_the_register_number_alone(self):
		block = legal_block.build({"register_number": "123"}, [], "", lambda text: text, money)
		assert block["lines"] == ["Register court: 123"]

	def test_the_court_name(self):
		assert legal_block.court_name(" Musterstadt ") == "Amtsgericht Musterstadt"
		assert legal_block.court_name("Amtsgericht Musterstadt") == "Amtsgericht Musterstadt"
		assert legal_block.court_name("") == ""


class TestCompanyFields:
	def test_the_tab_follows_the_first_tab_and_holds_every_table(self):
		found = fields.identity_fields(with_register=False)
		assert found[0] == {
			"fieldname": "legal_tax_tab",
			"label": "Legal and Tax",
			"fieldtype": "Tab Break",
			"insert_after": "old_parent",
			"module": "ERP-Germany",
		}
		tables = [(field["fieldname"], field["options"]) for field in found if field["fieldtype"] == "Table"]
		assert tables == [(name, doctype) for name, (doctype, _label) in fields.TABLES.items()]
		assert all(field["module"] == "ERP-Germany" for field in found)

	def test_each_field_follows_the_one_before(self):
		for with_register in (False, True):
			found = fields.identity_fields(with_register)
			for before, field in itertools.pairwise(found):
				assert field["insert_after"] == before["fieldname"]

	def test_the_register_fields_only_without_erpnext_germany(self):
		assert not set(fields.REGISTER_FIELDS) & set(fields.own_fieldnames(False))
		assert set(fields.REGISTER_FIELDS) <= set(fields.own_fieldnames(True))
		register = {field["fieldname"]: field for field in fields.register_fields("x")}
		assert register["register_type"]["options"].split("\n") == [
			"",
			"HRA",
			"HRB",
			"GnR",
			"GsR",
			"PR",
			"VR",
		]
		assert register["register_court"]["fieldtype"] == "Data"

	def test_the_private_tables_lie_on_permission_level_1(self):
		levels = {field["fieldname"]: field.get("permlevel", 0) for field in fields.identity_fields(False)}
		assert {name for name, level in levels.items() if level == 1} == {
			*fields.PRIVATE_TABLES,
			*(f"{name}_section" for name in fields.PRIVATE_TABLES),
		}

	def test_the_documented_fields_of_company(self):
		own = set(fields.own_fieldnames(True))
		for fieldname in (
			"legal_form",
			"registered_office",
			"place_of_management",
			"legal_form_other",
			"share_capital",
			*(fieldname for fieldname, _label, _type in fields.FILING_ADDRESS),
			"outstanding_contributions",
			"business_purpose",
			*fields.TABLES,
		):
			assert fieldname in own


def regime(start, end=None, small=False, taxation=fields.AGREED, extension=False, name=None) -> dict:
	row = {
		"from_date": start,
		"to_date": end,
		"small_business": small,
		"vat_taxation": taxation,
		"permanent_extension": extension,
	}
	if name:
		row["name"] = name
	return row


def spans(rows) -> list[tuple]:
	return [
		(row["from_date"], row["to_date"], row["permanent_extension"], row["vat_taxation"], row.get("name"))
		for row in rows
	]


class TestRanges:
	def test_officers_of_a_range_by_their_first_day_and_role(self):
		rows = [
			officer("B", start=D(2026, 7, 1)),
			officer("A", end=D(2026, 1, 31)),
			{**officer("C"), "role": fields.SUPERVISORY_CHAIR},
		]
		found = rules.officers_between(rows, D(2026, 1, 1), D(2026, 12, 31))
		assert [row["officer_name"] for row in found] == ["A", "C", "B"]
		directors = rules.officers_between(rows, D(2026, 2, 1), D(2026, 12, 31), [fields.MANAGING_DIRECTOR])
		assert [row["officer_name"] for row in directors] == ["B"]

	def test_rows_of_an_open_range(self):
		rows = [officer("A", end=D(2026, 1, 31)), officer("B", start=D(2030, 1, 1))]
		assert [row["officer_name"] for row in rules.rows_between(rows, D(2026, 2, 1), None)] == ["B"]


class TestRecordRegime:
	def test_a_fact_from_a_day_splits_the_row_that_covers_it(self):
		rows = [regime(D(2026, 1, 1), name="r1")]
		found, changes = rules.record_regime(rows, D(2027, 1, 1), None, {"permanent_extension": True})
		assert spans(found) == [
			(D(2026, 1, 1), D(2026, 12, 31), False, fields.AGREED, "r1"),
			(D(2027, 1, 1), None, True, fields.AGREED, None),
		]
		assert changes == [rules.RegimeChange(D(2027, 1, 1), None, "permanent_extension", False, True)]
		assert rows == [regime(D(2026, 1, 1), name="r1")]

	def test_a_fact_for_a_stretch_keeps_the_days_after_it(self):
		rows = [regime(D(2026, 1, 1), name="r1")]
		found, _ = rules.record_regime(rows, D(2026, 3, 1), D(2026, 6, 30), {"permanent_extension": True})
		assert spans(found) == [
			(D(2026, 1, 1), D(2026, 2, 28), False, fields.AGREED, "r1"),
			(D(2026, 3, 1), D(2026, 6, 30), True, fields.AGREED, None),
			(D(2026, 7, 1), None, False, fields.AGREED, None),
		]

	def test_rows_per_calendar_year_take_the_fact_for_the_year(self):
		rows = [
			regime(D(2026, 1, 1), D(2026, 12, 31), name="y2026"),
			regime(D(2027, 1, 1), D(2027, 12, 31), name="y2027"),
		]
		found, changes = rules.record_regime(
			rows, D(2027, 1, 1), D(2027, 12, 31), {"permanent_extension": True}
		)
		assert spans(found) == [
			(D(2026, 1, 1), D(2026, 12, 31), False, fields.AGREED, "y2026"),
			(D(2027, 1, 1), D(2027, 12, 31), True, fields.AGREED, "y2027"),
		]
		assert changes == [
			rules.RegimeChange(D(2027, 1, 1), D(2027, 12, 31), "permanent_extension", False, True)
		]

	def test_rows_per_calendar_year_refuse_an_open_end_beyond_the_last_year(self):
		rows = [regime(D(2026, 1, 1), D(2026, 12, 31), name="y2026")]
		with pytest.raises(rules.RegimeRefused) as refused:
			rules.record_regime(rows, D(2026, 1, 1), None, {"permanent_extension": True})
		assert (refused.value.code, refused.value.args_of_message) == (
			"tax_regime.unknown_days",
			(D(2027, 1, 1),),
		)

	def test_a_row_that_starts_on_the_day_takes_the_fact(self):
		rows = [regime(D(2026, 1, 1), D(2026, 12, 31), name="r1"), regime(D(2027, 1, 1), name="r2")]
		found, changes = rules.record_regime(rows, D(2027, 1, 1), None, {"permanent_extension": True})
		assert spans(found)[1] == (D(2027, 1, 1), None, True, fields.AGREED, "r2")
		assert [change.from_date for change in changes] == [D(2027, 1, 1)]

	def test_false_over_true_revokes_an_extension(self):
		rows = [regime(D(2027, 1, 1), extension=True, name="r1")]
		found, changes = rules.record_regime(rows, D(2027, 7, 1), None, {"permanent_extension": False})
		assert spans(found) == [
			(D(2027, 1, 1), D(2027, 6, 30), True, fields.AGREED, "r1"),
			(D(2027, 7, 1), None, False, fields.AGREED, None),
		]
		assert changes == [rules.RegimeChange(D(2027, 7, 1), None, "permanent_extension", True, False)]

	def test_a_later_row_takes_the_fact_too(self):
		rows = [regime(D(2026, 1, 1), D(2026, 12, 31), name="r1"), regime(D(2027, 1, 1), name="r2")]
		found, changes = rules.record_regime(rows, D(2026, 6, 1), None, {"vat_taxation": fields.RECEIVED})
		assert [row["vat_taxation"] for row in found] == [fields.AGREED, fields.RECEIVED, fields.RECEIVED]
		assert [(change.from_date, change.to_date) for change in changes] == [
			(D(2026, 6, 1), D(2026, 12, 31)),
			(D(2027, 1, 1), None),
		]

	def test_an_empty_vat_taxation_is_filled(self):
		rows = [regime(D(2026, 1, 1), D(2026, 12, 31), taxation="", name="r1")]
		found, changes = rules.record_regime(
			rows, D(2026, 1, 1), D(2026, 12, 31), {"vat_taxation": fields.RECEIVED}
		)
		assert spans(found) == [(D(2026, 1, 1), D(2026, 12, 31), False, fields.RECEIVED, "r1")]
		assert changes == [
			rules.RegimeChange(D(2026, 1, 1), D(2026, 12, 31), "vat_taxation", "", fields.RECEIVED)
		]

	def test_what_is_already_recorded_changes_nothing(self):
		rows = [regime(D(2026, 1, 1), extension=True, name="r1")]
		found, changes = rules.record_regime(rows, D(2027, 1, 1), None, {"permanent_extension": 1})
		assert changes == []
		assert found == rows and found[0] is not rows[0]

	def test_days_without_a_row_need_all_three_attributes(self):
		rows = [regime(D(2026, 1, 1), D(2026, 12, 31), name="r1")]
		every = {"small_business": False, "vat_taxation": fields.AGREED, "permanent_extension": True}
		found, changes = rules.record_regime(rows, D(2026, 6, 1), None, every)
		assert spans(found) == [
			(D(2026, 1, 1), D(2026, 5, 31), False, fields.AGREED, "r1"),
			(D(2026, 6, 1), None, True, fields.AGREED, None),
		]
		assert rules.RegimeChange(D(2027, 1, 1), None, "small_business", None, False) in changes

	def test_a_gap_between_rows_gets_a_row_of_its_own(self):
		rows = [
			regime(D(2026, 1, 1), D(2026, 3, 31), name="r1"),
			regime(D(2026, 7, 1), D(2026, 12, 31), name="r2"),
		]
		every = {"small_business": True, "vat_taxation": fields.AGREED, "permanent_extension": False}
		found, _ = rules.record_regime(rows, D(2026, 5, 1), D(2026, 5, 31), every)
		assert [(row["from_date"], row["to_date"], row["small_business"]) for row in found] == [
			(D(2026, 1, 1), D(2026, 3, 31), False),
			(D(2026, 5, 1), D(2026, 5, 31), True),
			(D(2026, 7, 1), D(2026, 12, 31), False),
		]
		found, _ = rules.record_regime([], D(2026, 1, 1), None, every)
		assert [(row["from_date"], row["to_date"]) for row in found] == [(D(2026, 1, 1), None)]

	def test_a_new_row_never_swallows_a_row_the_user_entered(self):
		rows = [regime(D(2026, 1, 1), D(2026, 6, 30), extension=True, name="r1")]
		every = {"small_business": False, "vat_taxation": fields.AGREED, "permanent_extension": True}
		found, _ = rules.record_regime(rows, D(2026, 7, 1), D(2026, 12, 31), every)
		assert spans(found) == [
			(D(2026, 1, 1), D(2026, 6, 30), True, fields.AGREED, "r1"),
			(D(2026, 7, 1), D(2026, 12, 31), True, fields.AGREED, None),
		]

	def test_pieces_the_record_made_join_again(self):
		rows = [regime(D(2026, 1, 1), name="r1"), regime(D(2025, 1, 1), D(2025, 12, 31), name="r0")]
		found, changes = rules.record_regime(
			rows, D(2025, 7, 1), D(2026, 6, 30), {"permanent_extension": False}
		)
		assert changes == []
		found, changes = rules.record_regime(
			[
				regime(D(2025, 1, 1), D(2025, 12, 31), extension=True, name="r0"),
				regime(D(2026, 1, 1), name="r1"),
			],
			D(2025, 7, 1),
			D(2026, 6, 30),
			{"permanent_extension": False},
		)
		assert spans(found) == [
			(D(2025, 1, 1), D(2025, 6, 30), True, fields.AGREED, "r0"),
			(D(2025, 7, 1), None, False, fields.AGREED, None),
		]
		assert len(changes) == 1

	@pytest.mark.parametrize(
		("start", "end", "values", "code"),
		[
			(D(2026, 1, 1), None, {}, "tax_regime.nothing"),
			(D(2026, 1, 1), None, {"permanent_extension": None}, "tax_regime.nothing"),
			(D(2026, 2, 1), D(2026, 1, 1), {"permanent_extension": True}, "tax_regime.range"),
			(D(2026, 1, 1), None, {"vat_taxation": "Soll"}, "tax_regime.value"),
		],
	)
	def test_refused_records(self, start, end, values, code):
		with pytest.raises(rules.RegimeRefused) as refused:
			rules.record_regime([regime(D(2026, 1, 1))], start, end, values)
		assert refused.value.code == code

	def test_an_unknown_attribute_is_a_programming_error(self):
		with pytest.raises(ValueError, match="no attribute"):
			rules.record_regime([regime(D(2026, 1, 1))], D(2026, 1, 1), None, {"tax_office": "x"})


WINDOW = [D(2026, 1, 1) + timedelta(days=offset) for offset in range(40)]


def random_rows(rng: random.Random) -> list[dict]:
	"""Rows that never overlap over the window, with gaps, closed and open ends and random values."""
	rows, day = [], WINDOW[0] - timedelta(days=rng.randint(0, 3))
	while day <= WINDOW[-1]:
		day += timedelta(days=rng.choice((0, 0, 0, 2)))
		length = rng.randint(1, 12)
		end = None if rng.random() < 0.15 else day + timedelta(days=length - 1)
		rows.append(
			regime(
				day,
				end,
				small=rng.random() < 0.5,
				taxation=rng.choice((fields.AGREED, fields.RECEIVED, "")),
				extension=rng.random() < 0.5,
				name=f"r{len(rows)}",
			)
		)
		if end is None:
			break
		day = end + timedelta(days=1)
	rng.shuffle(rows)
	return rows


def by_day(rows) -> dict:
	"""The attributes of the regime on each day of the window, None where no row covers it."""
	return {
		day: (
			{name: found[name] for name in rules.REGIME_ATTRIBUTES}
			if (found := rules.regime_on(rows, day))
			else None
		)
		for day in WINDOW
	}


class TestRecordRegimeProperties:
	def test_invariants_over_random_cases(self):
		rng = random.Random(20261230)  # noqa: S311
		refused = recorded = 0
		for _case in range(3000):
			rows = random_rows(rng)
			start = rng.choice(WINDOW)
			end = None if rng.random() < 0.3 else start + timedelta(days=rng.randint(0, 15))
			names = rng.sample(rules.REGIME_ATTRIBUTES, rng.randint(1, 3))
			values = {
				name: rng.choice((fields.AGREED, fields.RECEIVED))
				if name == "vat_taxation"
				else rng.random() < 0.5
				for name in names
			}
			before = by_day(rows)
			try:
				found, changes = rules.record_regime(rows, start, end, values)
			except rules.RegimeRefused as error:
				assert error.code == "tax_regime.unknown_days"
				assert (
					len(names) < 3
					and any(
						before[day] is None for day in WINDOW if day >= start and (end is None or day <= end)
					)
				) or error.args_of_message[0] > WINDOW[-1]
				refused += 1
				continue
			recorded += 1
			ordered = sorted(found, key=lambda row: row["from_date"])
			for first, second in itertools.pairwise(ordered):
				assert first["to_date"] is not None and first["to_date"] < second["from_date"]
			after = by_day(found)
			for day in WINDOW:
				inside = day >= start and (end is None or day <= end)
				if not inside:
					assert after[day] == before[day]
					continue
				assert after[day] is not None
				for name in rules.REGIME_ATTRIBUTES:
					expected = values[name] if name in values else before[day][name]
					assert after[day][name] == expected
				changed = {
					change.attribute: (change.old, change.new)
					for change in changes
					if change.from_date <= day and (change.to_date is None or day <= change.to_date)
				}
				for name in values:
					old = before[day][name] if before[day] else None
					assert changed.get(name) == ((old, values[name]) if old != values[name] else None)
			kept = {row["name"]: row for row in found if row.get("name")}
			for row in rows:
				outside = (row["to_date"] is not None and row["to_date"] < start) or (
					end is not None and row["from_date"] > end
				)
				if outside:
					assert kept[row["name"]] == row
			again, more = rules.record_regime(found, start, end, values)
			assert more == [] and again == found
		assert refused > 100 and recorded > 1000


def vat_row(number, start=START, end=None):
	return {"kind": fields.VAT_ID, "number": number, "valid_from": start, "valid_to": end}


class TestOwnVatId:
	def test_a_vat_id_row_comes_before_tax_id(self):
		rows = [registration(), vat_row("DE136695976")]
		assert rules.vat_id_on(rows, "97/815/08154", D(2026, 5, 1)) == "DE136695976"
		assert rules.vat_id_on(rows, "DE999999995", D(2026, 5, 1)) == "DE136695976"

	def test_once_a_vat_id_row_exists_the_rows_alone_decide(self):
		rows = [vat_row("DE136695976", start=D(2026, 3, 1))]
		assert rules.vat_id_on(rows, "DE136695976", D(2026, 2, 28)) == ""
		assert rules.vat_id_on(rows, "DE136695976", D(2026, 3, 1)) == "DE136695976"
		assert rules.newest_vat_id([vat_row("DE136695976", start=None)], "DE999999995") == ""

	def test_tax_id_is_the_fallback_only_without_a_vat_id_row(self):
		assert rules.vat_id_on([registration()], "DE999999995", D(2026, 5, 1)) == "DE999999995"
		assert rules.vat_id_on([], "97/815/08154", D(2026, 5, 1)) == ""
		assert rules.vat_id_on([vat_row("  ")], " ATU12345678 ", D(2026, 5, 1)) == "ATU12345678"

	def test_without_a_day_the_row_that_starts_last(self):
		rows = [vat_row("DE136695976", end=D(2026, 12, 31)), vat_row("DE999999995", start=D(2027, 1, 1))]
		assert rules.newest_vat_id(rows, "DE111111125") == "DE999999995"
		assert rules.newest_vat_id([], "DE111111125") == "DE111111125"
		assert rules.newest_vat_id([], "97/815/08154") == ""

	def test_tax_id_and_the_rows_must_not_name_two_vat_ids(self):
		rows = [vat_row("DE 136 695 976")]
		assert rules.check_vat_id_conflict("DE136695976", rows) == []
		assert rules.check_vat_id_conflict("97/815/08154", rows) == []
		assert rules.check_vat_id_conflict("DE999999995", []) == []
		(problem,) = rules.check_vat_id_conflict("DE999999995", rows)
		assert problem.args == ("DE999999995", "DE136695976") and not problem.warning
		assert rules.check_company("DE999999995", {"tax_registrations": rows}, {})[0] == problem

	def test_a_vat_id_row_is_checked_like_a_german_vat_id(self):
		label = fields.TABLES["tax_registrations"][1]
		assert rules.check_registrations([vat_row("DE136695976")], {}) == []
		(form,) = rules.check_registrations([vat_row("ATU12345678")], {})
		assert form.message == rules.MESSAGES["vat_id.form"] and form.args[:2] == (1, label)
		(digit,) = rules.check_registrations([vat_row("DE136695975")], {})
		assert digit.message == rules.CHECK_DIGIT and digit.warning

	def test_vat_id_rows_overlap_with_each_other_only(self):
		rows = [vat_row("DE136695976"), vat_row("DE999999995", start=D(2026, 6, 1)), registration()]
		(problem,) = rules.check_periods({"tax_registrations": rows})
		assert problem.args[:2] == (1, 2)


class TestFirstDayDerived:
	def test_a_piece_whose_first_day_the_record_sets_is_not_derived(self):
		rows = [{**regime(D(2026, 1, 1), name="r1"), "first_day_derived": True}]
		found, _ = rules.record_regime(rows, D(2026, 3, 1), D(2026, 6, 30), {"permanent_extension": True})
		assert [(row["from_date"], row["first_day_derived"]) for row in found] == [
			(D(2026, 1, 1), True),
			(D(2026, 3, 1), False),
			(D(2026, 7, 1), False),
		]

	def test_rows_without_the_marker_stay_without_it(self):
		found, _ = rules.record_regime(
			[regime(D(2026, 1, 1))], D(2026, 3, 1), None, {"permanent_extension": True}
		)
		assert all("first_day_derived" not in row for row in found)

	def test_a_changed_first_day(self):
		assert rules.first_day_changed(
			{"valid_from": D(2026, 1, 1)}, {"valid_from": D(2026, 2, 1)}, "tax_registrations"
		)
		assert not rules.first_day_changed(
			{"from_date": D(2026, 1, 1)}, {"from_date": D(2026, 1, 1)}, "officers"
		)
		assert not rules.first_day_changed(None, {"from_date": D(2026, 1, 1)}, "officers")
		assert set(fields.FIRST_DAY) == set(fields.TABLES)


class TestIdentitySchema:
	def test_before_the_model_sync_no_table_and_no_schema(self):
		schema, row_fields = rules.identity_schema(lambda field: False, lambda doctype, field: None)
		assert (schema, row_fields) == (False, {"first_day_derived": []})

	def test_tables_without_the_new_field_yet(self):
		schema, row_fields = rules.identity_schema(
			lambda field: True, lambda doctype, field: doctype != "Company Officer"
		)
		assert schema is True
		assert row_fields == {"first_day_derived": [table for table in fields.TABLES if table != "officers"]}

	def test_a_missing_child_doctype_is_no_schema(self):
		missing = fields.TABLES["tax_regimes"][0]
		schema, row_fields = rules.identity_schema(
			lambda field: True, lambda doctype, field: None if doctype == missing else True
		)
		assert schema is False and "tax_regimes" not in row_fields["first_day_derived"]

	def test_everything_in_place(self):
		schema, row_fields = rules.identity_schema(lambda field: True, lambda doctype, field: True)
		assert (schema, row_fields["first_day_derived"]) == (True, list(fields.TABLES))
