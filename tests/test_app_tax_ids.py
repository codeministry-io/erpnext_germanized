"""German tax identifiers, with the examples of the ELSTER document "Prüfung der Steuer- und
Steueridentifikationsnummer" (Stand 16 November 2026): table 4-1 for the Steuernummer, table 2-1 for the steuerliche
Identifikationsnummer."""

import pytest

from erp_germany import tax_ids

# Table 4-1: the form on a notice and the 13-digit form, one test tax office per state.
EXAMPLES = {
	"Baden-Württemberg": ("66815/08156", "2866081508156"),
	"Bayern": ("198/815/08152", "9198081508152"),
	"Berlin": ("97/815/08154", "1197081508154"),
	"Brandenburg": ("098/815/08157", "3098081508157"),
	"Bremen": ("97 123 01233", "2497012301233"),
	"Hamburg": ("93/815/08150", "2293081508150"),
	"Hessen": ("053 815 08158", "2653081508158"),
	"Mecklenburg-Vorpommern": ("098/815/08157", "4098081508157"),
	"Niedersachsen": ("88/815/08158", "2388081508158"),
	"Nordrhein-Westfalen": ("400/8150/8159", "5400081508159"),
	"Rheinland-Pfalz": ("99/815/08152", "2799081508152"),
	"Saarland": ("096/815/08187", "1096081508187"),
	"Sachsen": ("248/815/08156", "3248081508156"),
	"Sachsen-Anhalt": ("198/815/08152", "3198081508152"),
	"Schleswig-Holstein": ("38/815/08154", "2138081508154"),
	"Thüringen": ("198/815/08152", "4198081508152"),
}
MORE_ELSTER = ("9296081508153", "5500081508151", "5600081508154")
# Table 2-1: identification numbers, the first a test number.
TAX_ID_NUMBERS = ("86095742719", "47036892816", "65929970489", "57549285017", "25768131411")
TEST_TAX_ID_NUMBER = "02476291358"


def with_check(elster: str, digit: int) -> str:
	return elster[:12] + str(digit)


class TestForms:
	def test_every_state_has_a_scheme_and_a_check_digit(self):
		assert set(tax_ids.SCHEMES) == set(tax_ids.STATES) == set(EXAMPLES) == set(tax_ids.CHECK_DIGITS)

	@pytest.mark.parametrize(("state", "notice", "elster"), [(s, *pair) for s, pair in EXAMPLES.items()])
	def test_the_form_of_the_notice_becomes_the_13_digit_form(self, state, notice, elster):
		assert tax_ids.elster_tax_number(state, notice) == elster

	@pytest.mark.parametrize(("state", "elster"), [(s, pair[1]) for s, pair in EXAMPLES.items()])
	def test_the_13_digit_form_tells_its_state(self, state, elster):
		assert tax_ids.elster_tax_number(state, elster) == elster
		assert tax_ids.elster_tax_number(None, elster) == elster
		assert tax_ids.state_of(elster) == state

	def test_the_saarland_has_the_bavarian_form(self):
		assert tax_ids.elster_tax_number("Saarland", "096/815/08187") == "1096081508187"
		assert tax_ids.elster_tax_number("Saarland", "96/815/08187") is None

	def test_hessen_without_its_leading_0(self):
		assert tax_ids.elster_tax_number("Hessen", "53 815 08158") == "2653081508158"

	def test_the_tax_office_number_is_the_start_of_the_13_digit_form(self):
		assert tax_ids.tax_office_number("2866081508156") == "2866"

	def test_a_number_of_another_state_does_not_fit(self):
		assert tax_ids.elster_tax_number("Bayern", EXAMPLES["Berlin"][1]) is None
		assert tax_ids.elster_tax_number("Bayern", EXAMPLES["Berlin"][0]) is None

	def test_the_13_digit_form_has_a_0_after_the_tax_office(self):
		assert tax_ids.elster_tax_number(None, "1197181508154") is None

	def test_a_notice_form_must_start_as_in_its_state(self):
		assert tax_ids.elster_tax_number("Sachsen", "148/815/08156") is None

	@pytest.mark.parametrize("number", ["", "97/815/0815", "97/815/081540", "97/815/08l54", "8815081508154"])
	def test_letters_wrong_lengths_and_unknown_offices_do_not_fit(self, number):
		assert tax_ids.elster_tax_number("Berlin", number) is None

	def test_without_a_state_only_the_13_digit_form(self):
		assert tax_ids.elster_tax_number(None, "97/815/08154") is None
		assert tax_ids.elster_tax_number("Atlantis", "97/815/08154") is None
		assert tax_ids.state_of("12") is None
		assert tax_ids.state_of("x" * 13) is None


class TestFormalChecks:
	@pytest.mark.parametrize("elster", [pair[1] for pair in EXAMPLES.values()])
	def test_the_examples_pass(self, elster):
		assert tax_ids.formal_problems(elster) == []

	@pytest.mark.parametrize("district", ["000", "998", "999"])
	def test_forbidden_districts(self, district):
		assert tax_ids.formal_problems(f"11970{district}08154") == ["district"]

	def test_districts_below_100_in_the_bavarian_group(self):
		assert tax_ids.formal_problems("9198009908152") == ["district"]
		assert tax_ids.formal_problems("1197009908154") == []

	def test_bavaria_has_no_number_of_nines(self):
		assert tax_ids.formal_problems("9198099999999") == ["district", "personal number"]
		assert tax_ids.formal_problems("9198081599999") == []

	def test_nrw_districts_and_personal_numbers(self):
		assert tax_ids.formal_problems("5400009998159") == ["district"]
		assert tax_ids.formal_problems("5400081500009") == ["personal number"]
		assert tax_ids.formal_problems("5400081500010") == []

	def test_a_number_of_zeros(self):
		assert "district" in tax_ids.formal_problems("1100000000000")

	def test_no_13_digit_form(self):
		assert tax_ids.formal_problems("8815081508154") == ["form"]
		assert tax_ids.formal_problems("1197181508154") == ["form"]


class TestCheckDigits:
	@pytest.mark.parametrize("elster", [*(pair[1] for pair in EXAMPLES.values()), *MORE_ELSTER])
	def test_every_example_has_its_check_digit(self, elster):
		assert tax_ids.check_digit_fits(elster)

	@pytest.mark.parametrize("elster", [*(pair[1] for pair in EXAMPLES.values()), *MORE_ELSTER])
	def test_every_other_digit_does_not_fit(self, elster):
		wrong = [digit for digit in range(10) if tax_ids.check_digit_fits(with_check(elster, digit))]
		assert wrong == [int(elster[12])]

	def test_the_worked_examples_of_section_6(self):
		assert tax_ids._modified_eleven("279908150815", tax_ids.CHECK_DIGITS["Rheinland-Pfalz"][1]) == 2
		assert tax_ids._two("286608150815") == 6
		assert tax_ids._eleven("919808150815", tax_ids.ELEVEN) == 2
		assert tax_ids._eleven("540008150815", tax_ids.CHECK_DIGITS["Nordrhein-Westfalen"][1], nrw=True) == 9

	def test_a_sum_that_is_a_multiple_gives_0(self):
		def raw_sum(body: str) -> int:
			return sum(
				tax_ids._digit_root(((int(digit) + summand) % 10) * factor)
				for digit, summand, factor in zip(
					body, tax_ids.TWO_SUMMANDS, tax_ids.TWO_FACTORS, strict=True
				)
			)

		total = next(f"2866081{n:05d}" for n in range(100000) if raw_sum(f"2866081{n:05d}") % 10 == 0)
		assert tax_ids._two(total) == 0
		assert tax_ids._modified_eleven("000000000000", (0,) * 12) == 0
		assert tax_ids._eleven("000000000000", tax_ids.ELEVEN) == 0

	def test_a_two_digit_check_digit_is_no_valid_number(self):
		body = next(
			f"9198081{n:05d}"
			for n in range(100000)
			if tax_ids._eleven(f"9198081{n:05d}", tax_ids.ELEVEN) is None
		)
		assert not any(tax_ids.check_digit_fits(body + str(digit)) for digit in range(10))

	def test_berlin_chooses_procedure_a_or_b_by_office_and_district(self):
		assert tax_ids._berlin_procedures("1115081508154") == (tax_ids.BERLIN_B,)
		assert tax_ids._berlin_procedures("1113081508154") == (tax_ids.BERLIN_A,)
		assert tax_ids._berlin_procedures("1113030008154") == (tax_ids.BERLIN_B,)
		assert tax_ids._berlin_procedures("1116001508154") == (tax_ids.BERLIN_B,)
		assert tax_ids._berlin_procedures("1119068008154") == (tax_ids.BERLIN_B,)
		assert tax_ids._berlin_procedures("1119068108154") == (tax_ids.BERLIN_A,)
		assert tax_ids._berlin_procedures("1199081508154") == (tax_ids.BERLIN_A, tax_ids.BERLIN_B)

	def test_a_number_without_state_has_no_check_digit(self):
		assert not tax_ids.check_digit_fits("8815081508154")


class TestIdentificationNumber:
	@pytest.mark.parametrize("number", TAX_ID_NUMBERS)
	def test_the_examples_of_table_2_1(self, number):
		assert tax_ids.has_tax_id_number_format(number)
		assert tax_ids.is_tax_id_number(number)

	def test_a_test_number_starts_with_0(self):
		assert tax_ids.has_tax_id_number_format(TEST_TAX_ID_NUMBER)
		assert tax_ids.is_test_tax_id_number(TEST_TAX_ID_NUMBER)
		assert not tax_ids.is_tax_id_number(TEST_TAX_ID_NUMBER)
		assert not tax_ids.is_test_tax_id_number("")

	@pytest.mark.parametrize(
		"number",
		[
			"1234567890" + "1",  # no digit repeats
			"1122345678" + "1",  # two digits repeat
			"1112345678" + "1",  # three in a row
			"1111234567" + "1",  # four times
			"123456789",
			"1234567890a",
		],
	)
	def test_wrong_forms(self, number):
		assert not tax_ids.has_tax_id_number_format(number)

	def test_three_times_but_not_in_a_row(self):
		assert tax_ids.has_tax_id_number_format("65929970489")

	def test_a_wrong_check_digit(self):
		assert not tax_ids.is_tax_id_number("86095742718")

	def test_the_check_digit_of_iso_7064_mod_11_10(self):
		assert tax_ids.mod_11_10("8609574271") == 9


class TestVatIds:
	def test_a_vat_id_with_its_check_digit(self):
		assert tax_ids.is_vat_id("DE136695976")
		assert tax_ids.is_vat_id("de 136 695 976")

	@pytest.mark.parametrize("value", ["DE136695975", "DE13669597", "AT136695976", "", "DE1366959760"])
	def test_a_wrong_vat_id(self, value):
		assert not tax_ids.is_vat_id(value)

	def test_a_check_digit_of_10_becomes_0(self):
		def raw(digits: str) -> int:
			product = 10
			for digit in digits:
				product = (2 * ((int(digit) + product) % 10 or 10)) % 11
			return 11 - product

		digits = next(f"{n:08d}" for n in range(10_000_000, 10_100_000) if raw(f"{n:08d}") == 10)
		assert tax_ids.mod_11_10(digits) == 0
		assert tax_ids.is_vat_id(f"DE{digits}0")

	@pytest.mark.parametrize("value", ["DE136695976", "DE136695976-00001", "de136695976-00042"])
	def test_an_economic_id(self, value):
		assert tax_ids.is_economic_id(value)

	@pytest.mark.parametrize(
		"value", ["DE136695976-00000", "DE136695975-00001", "DE136695976-0001", "136695976"]
	)
	def test_a_wrong_economic_id(self, value):
		assert not tax_ids.is_economic_id(value)

	def test_the_forms_without_the_check_digit(self):
		assert tax_ids.has_vat_id_format("DE123456789") and not tax_ids.is_vat_id("DE123456789")
		assert not tax_ids.has_vat_id_format("DE12345678")
		assert tax_ids.has_economic_id_format("DE123456789-00001")
		assert not tax_ids.has_economic_id_format("DE123456789-00000")

	def test_a_municipality_key_has_eight_digits(self):
		assert tax_ids.is_municipality_key("09162000")
		assert not tax_ids.is_municipality_key("0916200")
		assert not tax_ids.is_municipality_key("0916200a")

	def test_foreign_vat_ids(self):
		assert tax_ids.is_foreign_vat_id("ATU12345678", "at")
		assert tax_ids.is_foreign_vat_id("EL123456789", "GR")
		assert tax_ids.is_foreign_vat_id("XI123456789", "GB")
		assert tax_ids.is_foreign_vat_id("GB123456789", "GB")
		assert tax_ids.is_foreign_vat_id("CHE-123.456.789 MWST", "CH")
		assert tax_ids.is_foreign_vat_id("CHE-123.456.789 TVA", "ch")
		assert tax_ids.is_foreign_vat_id("CHE123456789", "CH")
		assert not tax_ids.is_foreign_vat_id("CH123456789", "CH")
		assert not tax_ids.is_foreign_vat_id("FR12345678901", "AT")
		assert not tax_ids.is_foreign_vat_id("DE136695976", "DE")
		assert not tax_ids.is_foreign_vat_id("AT1", "AT")


class TestStateCodes:
	def test_names_and_codes(self):
		assert tax_ids.state_name("BY") == "Bayern" == tax_ids.state_name("Bayern")
		assert tax_ids.state_name(" nw ") == "Nordrhein-Westfalen"
		assert tax_ids.state_name("XX") is None and tax_ids.state_name(None) is None
		assert tax_ids.state_code("Saarland") == "SL" and tax_ids.state_code("ZZ") is None
		assert len(set(tax_ids.STATE_CODES.values())) == 16

	def test_a_code_works_where_a_name_does(self):
		assert tax_ids.elster_tax_number("SL", "096/815/08187") == "1096081508187"
		assert tax_ids.state_of("1096081508187", as_code=True) == "SL"


class TestNoticeForm:
	@pytest.mark.parametrize(("state", "notice", "elster"), [(s, *pair) for s, pair in EXAMPLES.items()])
	def test_the_13_digit_form_becomes_the_form_of_the_notice(self, state, notice, elster):
		assert tax_ids.notice_tax_number(elster) == notice

	def test_no_notice_form_without_a_state_or_with_the_wrong_digit(self):
		assert tax_ids.notice_tax_number("8815081508154") is None
		assert tax_ids.notice_tax_number("1197181508154") is None


class TestValidate:
	def codes(self, *args, **kwargs):
		return [(finding.code, finding.severity) for finding in tax_ids.validate(*args, **kwargs)]

	def test_tax_numbers(self):
		assert self.codes("tax_number", "97/815/08154", state="BE") == []
		assert self.codes("tax_number", "97/815/08155", state="Berlin") == [
			("tax_number.check_digit", "warning")
		]
		assert self.codes("tax_number", "97/000/08154", state="BE") == [("tax_number.district", "blocking")]
		assert self.codes("tax_number", "5400081500009") == [("tax_number.personal_number", "blocking")]
		assert self.codes("tax_number", "97/815/08154") == [("tax_number.needs_state", "blocking")]
		assert self.codes("tax_number", "9198081508152", state="BE") == [
			("tax_number.not_of_state", "blocking")
		]
		assert self.codes("tax_number", "8815081508154") == [("tax_number.form", "blocking")]

	def test_a_bavarian_notice_without_the_tax_office(self):
		assert self.codes("tax_number", "815/08152", state="BY") == [
			("tax_number.without_tax_office", "blocking")
		]

	def test_the_other_kinds(self):
		assert self.codes("tax_id_number", "86095742719") == []
		assert self.codes("tax_id_number", "1234567890") == [("tax_id_number.form", "blocking")]
		assert self.codes("tax_id_number", TEST_TAX_ID_NUMBER) == [("tax_id_number.test", "warning")]
		assert self.codes("tax_id_number", "86095742718") == [("tax_id_number.check_digit", "warning")]
		assert self.codes("vat_id", "DE136695976") == []
		assert self.codes("vat_id", "DE1") == [("vat_id.form", "blocking")]
		assert self.codes("vat_id", "DE136695975") == [("vat_id.check_digit", "warning")]
		assert self.codes("economic_id", "DE136695976-00001") == []
		assert self.codes("economic_id", "DE1") == [("economic_id.form", "blocking")]
		assert self.codes("economic_id", "DE136695975") == [("economic_id.check_digit", "warning")]
		assert self.codes("foreign_vat_id", "ATU12345678", country_code="AT") == []
		assert self.codes("foreign_vat_id", "ATU12345678") == [("foreign_vat_id.country", "blocking")]
		assert self.codes("foreign_vat_id", "FR1", country_code="AT") == [("foreign_vat_id.form", "blocking")]
		assert self.codes("municipality_key", "11000000") == []
		assert self.codes("municipality_key", "1") == [("municipality_key.form", "blocking")]

	def test_an_unknown_kind(self):
		with pytest.raises(ValueError, match="unknown kind"):
			tax_ids.validate("iban", "DE00")

	def test_the_finding_names_the_number(self):
		(finding,) = tax_ids.validate("vat_id", " DE1 ")
		assert finding.value == "DE1"
