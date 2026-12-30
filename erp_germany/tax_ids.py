"""German tax identifiers: the Steuernummer per Bundesland with its 13-digit ELSTER form, its formal checks and its
check digit, the USt-IdNr., the Wirtschafts-Identifikationsnummer, the steuerliche Identifikationsnummer, the Amtlicher
Gemeindeschlüssel and the VAT numbers of other states.

The rules for the Steuernummer and the steuerliche Identifikationsnummer follow the ELSTER document "Prüfung der
Steuer- und Steueridentifikationsnummer" (Stand 16 November 2026): table 4-1 for the forms on tax notices, section 5
for the formal checks, sections 6 and 7 for the check digits, section 2.2 for the identification number. The apps of
the family call this module instead of keeping their own copy (docs/schnittstellen.md)."""

import re
from collections import Counter
from dataclasses import dataclass

STATES = (
	"Baden-Württemberg",
	"Bayern",
	"Berlin",
	"Brandenburg",
	"Bremen",
	"Hamburg",
	"Hessen",
	"Mecklenburg-Vorpommern",
	"Niedersachsen",
	"Nordrhein-Westfalen",
	"Rheinland-Pfalz",
	"Saarland",
	"Sachsen",
	"Sachsen-Anhalt",
	"Schleswig-Holstein",
	"Thüringen",
)


# The two-letter codes of the states, as ELSTER and the official statistics use them.
STATE_CODES = {
	"Baden-Württemberg": "BW",
	"Bayern": "BY",
	"Berlin": "BE",
	"Brandenburg": "BB",
	"Bremen": "HB",
	"Hamburg": "HH",
	"Hessen": "HE",
	"Mecklenburg-Vorpommern": "MV",
	"Niedersachsen": "NI",
	"Nordrhein-Westfalen": "NW",
	"Rheinland-Pfalz": "RP",
	"Saarland": "SL",
	"Sachsen": "SN",
	"Sachsen-Anhalt": "ST",
	"Schleswig-Holstein": "SH",
	"Thüringen": "TH",
}
STATE_NAMES = {code: name for name, code in STATE_CODES.items()}


def state_name(state: str | None) -> str | None:
	"""The name of a state given by its name or its two-letter code; None for anything else."""
	if not state:
		return None
	if state in STATE_CODES:
		return state
	return STATE_NAMES.get(state.strip().upper())


def state_code(state: str | None) -> str | None:
	name = state_name(state)
	return STATE_CODES[name] if name else None


@dataclass(frozen=True)
class Scheme:
	"""How the form on a tax notice becomes the 13-digit form: the tax office number is ``lead`` followed by the first
	digits of the notice form, after dropping ``drop`` of them; ``first`` is the digit the notice form must start with,
	if any. ``elster`` is how the tax office numbers of the state begin."""

	length: int
	lead: str
	elster: str
	drop: int = 0
	first: str = ""


# Table 4-1 of the ELSTER document.
SCHEMES = {
	"Baden-Württemberg": Scheme(10, "28", "28"),
	"Bayern": Scheme(11, "9", "9"),
	"Berlin": Scheme(10, "11", "11"),
	"Brandenburg": Scheme(11, "3", "30", first="0"),
	"Bremen": Scheme(10, "24", "24"),
	"Hamburg": Scheme(10, "22", "22"),
	"Hessen": Scheme(11, "26", "26", drop=1, first="0"),
	"Mecklenburg-Vorpommern": Scheme(11, "4", "40", first="0"),
	"Niedersachsen": Scheme(10, "23", "23"),
	"Nordrhein-Westfalen": Scheme(11, "5", "5"),
	"Rheinland-Pfalz": Scheme(10, "27", "27"),
	"Saarland": Scheme(11, "1", "10", first="0"),
	"Sachsen": Scheme(11, "3", "32", first="2"),
	"Sachsen-Anhalt": Scheme(11, "3", "31", first="1"),
	"Schleswig-Holstein": Scheme(10, "21", "21"),
	"Thüringen": Scheme(11, "4", "41", first="1"),
}
NRW = "Nordrhein-Westfalen"
# States of the Bavarian programming group, whose districts start at 100 (section 5).
BAVARIAN_GROUP = {
	"Bayern",
	"Brandenburg",
	"Mecklenburg-Vorpommern",
	"Saarland",
	"Sachsen",
	"Sachsen-Anhalt",
	"Thüringen",
}

ELEVEN = (0, 5, 4, 3, 0, 2, 7, 6, 5, 4, 3, 2)
# Section 6.3 and 6.6.3: the procedure and its factors per state, over the first twelve digits of the 13-digit form.
CHECK_DIGITS: dict[str, tuple[str, tuple[int, ...]]] = {
	"Baden-Württemberg": ("2", ()),
	"Hessen": ("2", ()),
	"Schleswig-Holstein": ("2", ()),
	"Rheinland-Pfalz": ("modified 11", (0, 0, 1, 2, 0, 1, 2, 1, 2, 1, 2, 1)),
	"Bayern": ("11", ELEVEN),
	"Brandenburg": ("11", ELEVEN),
	"Mecklenburg-Vorpommern": ("11", ELEVEN),
	"Saarland": ("11", ELEVEN),
	"Sachsen": ("11", ELEVEN),
	"Sachsen-Anhalt": ("11", ELEVEN),
	"Thüringen": ("11", ELEVEN),
	"Bremen": ("11", (0, 0, 4, 3, 0, 2, 7, 6, 5, 4, 3, 2)),
	"Hamburg": ("11", (0, 0, 4, 3, 0, 2, 7, 6, 5, 4, 3, 2)),
	"Niedersachsen": ("11", (0, 0, 2, 9, 0, 8, 7, 6, 5, 4, 3, 2)),
	"Nordrhein-Westfalen": ("11 NRW", (0, 3, 2, 1, 0, 7, 6, 5, 4, 3, 2, 1)),
	"Berlin": ("Berlin", ()),
}
TWO_SUMMANDS = (0, 0, 9, 8, 0, 7, 6, 5, 4, 3, 2, 1)
TWO_FACTORS = (0, 0, 512, 256, 0, 128, 64, 32, 16, 8, 4, 2)
BERLIN_A = (0, 0, 0, 0, 0, 7, 6, 5, 8, 4, 3, 2)
BERLIN_B = (0, 0, 2, 9, 0, 8, 7, 6, 5, 4, 3, 2)
# Section 7.2: the procedure per Berlin tax office, and the districts where an office of procedure A uses B.
BERLIN_OFFICES_B = {"1115", "1118", "1131", "1132", "1133", "1134", "1135", "1136", "1137", "1138"}
BERLIN_OFFICES_B |= {"1194", "1195", "1196", "1197", "1198"}
BERLIN_EXCEPTIONS = {
	"1113": ((201, 693),),
	"1114": ((201, 693),),
	"1116": ((1, 29), (201, 693), (875, 899)),
	"1117": ((201, 693),),
	"1119": ((201, 639), (680, 680), (684, 684)),
	"1120": ((201, 693),),
	"1121": ((201, 693),),
	"1123": ((201, 693),),
	"1124": ((201, 693),),
	"1125": ((201, 693),),
	"1127": (),
	"1129": (),
	"1130": (),
}

SEPARATORS = re.compile(r"[\s/.-]")


def _digits(value: str) -> str | None:
	"""The digits of a number written with spaces, slashes, dots or hyphens; None when anything else is in it."""
	compact = SEPARATORS.sub("", value or "")
	return compact if compact.isdigit() else None


def state_of(elster: str, as_code: bool = False) -> str | None:
	"""The state a 13-digit form belongs to, from the start of its tax office number; its name, or its code."""
	digits = _digits(elster)
	if digits is None or len(digits) != 13:
		return None
	for state, scheme in SCHEMES.items():
		if digits.startswith(scheme.elster):
			return STATE_CODES[state] if as_code else state
	return None


def elster_tax_number(state: str | None, number: str) -> str | None:
	"""The 13-digit form of a Steuernummer, from the form on a tax notice of the state or from the 13-digit form, which
	also works without a state; None when the number does not fit. Hessen's notice form may lack its leading 0. The
	state may be given by its name or its two-letter code."""
	state = state_name(state) if state else state
	digits = _digits(number)
	if digits is None:
		return None
	if len(digits) == 13:
		found = state_of(digits)
		fits = found is not None and (not state or found == state) and digits[4] == "0"
		return digits if fits else None
	scheme = SCHEMES.get(state or "")
	if scheme is None:
		return None
	if state == "Hessen" and len(digits) == 10:
		digits = "0" + digits
	if len(digits) != scheme.length or not digits.startswith(scheme.first):
		return None
	office_digits = 4 - len(scheme.lead)
	office = scheme.lead + digits[scheme.drop : scheme.drop + office_digits]
	return office + "0" + digits[scheme.drop + office_digits :]


# How each state prints a Steuernummer on its notices (table 4-1): the groups of digits and their separators.
NOTICE_FORMS = {
	"Baden-Württemberg": ((5, "/"), (5, "")),
	"Bayern": ((3, "/"), (3, "/"), (5, "")),
	"Berlin": ((2, "/"), (3, "/"), (5, "")),
	"Brandenburg": ((3, "/"), (3, "/"), (5, "")),
	"Bremen": ((2, " "), (3, " "), (5, "")),
	"Hamburg": ((2, "/"), (3, "/"), (5, "")),
	"Hessen": ((3, " "), (3, " "), (5, "")),
	"Mecklenburg-Vorpommern": ((3, "/"), (3, "/"), (5, "")),
	"Niedersachsen": ((2, "/"), (3, "/"), (5, "")),
	"Nordrhein-Westfalen": ((3, "/"), (4, "/"), (4, "")),
	"Rheinland-Pfalz": ((2, "/"), (3, "/"), (5, "")),
	"Saarland": ((3, "/"), (3, "/"), (5, "")),
	"Sachsen": ((3, "/"), (3, "/"), (5, "")),
	"Sachsen-Anhalt": ((3, "/"), (3, "/"), (5, "")),
	"Schleswig-Holstein": ((2, "/"), (3, "/"), (5, "")),
	"Thüringen": ((3, "/"), (3, "/"), (5, "")),
}


def notice_tax_number(elster: str) -> str | None:
	"""The form on a notice of the state, from the 13-digit form: 2893081508152 becomes 93/815/08152."""
	state = state_of(elster)
	digits = _digits(elster)
	if state is None or digits is None or digits[4] != "0":
		return None
	scheme = SCHEMES[state]
	office = digits[:4].removeprefix(scheme.lead)
	if scheme.drop:
		office = "0" * scheme.drop + office
	notice = office + digits[5:]
	text, start = "", 0
	for length, separator in NOTICE_FORMS[state]:
		text += notice[start : start + length] + separator
		start += length
	return text


def tax_office_number(elster: str) -> str:
	"""The four-digit number of the tax office, the start of the 13-digit form."""
	return elster[:4]


def formal_problems(elster: str) -> list[str]:
	"""The formal checks of section 5 on a 13-digit form, each failed one by name; empty when it passes."""
	state = state_of(elster)
	if state is None or elster[4] != "0":
		return ["form"]
	problems = []
	if state == NRW:
		district, rest = elster[5:9], elster[9:]
		if district in ("0000", "0998", "0999"):
			problems.append("district")
		if int(rest) <= 9:
			problems.append("personal number")
		return problems
	district = elster[5:8]
	if district in ("000", "998", "999") or (state in BAVARIAN_GROUP and int(district) < 100):
		problems.append("district")
	if state == "Bayern" and elster[5:] == "99999999":
		problems.append("personal number")
	return problems


def _digit_root(number: int) -> int:
	return 0 if number == 0 else 1 + (number - 1) % 9


def _two(digits: str) -> int:
	"""Section 6.5, the 2er-Verfahren."""
	total = 0
	for digit, summand, factor in zip(digits, TWO_SUMMANDS, TWO_FACTORS, strict=True):
		total += _digit_root(((int(digit) + summand) % 10) * factor)
	return (10 - total % 10) % 10


def _modified_eleven(digits: str, factors: tuple[int, ...]) -> int:
	"""Section 6.4, the modified 11er-Verfahren of Rheinland-Pfalz."""
	total = 0
	for digit, factor in zip(digits, factors, strict=True):
		product = int(digit) * factor
		total += product % 10 + 1 if product > 9 else product
	return (10 - total % 10) % 10


def _eleven(digits: str, factors: tuple[int, ...], nrw: bool = False) -> int | None:
	"""Section 6.6, the 11er-Verfahren; None where it would give a check digit of two digits, which no valid number has."""
	total = sum(int(digit) * factor for digit, factor in zip(digits, factors, strict=True))
	check = total % 11 if nrw else (11 - total % 11) % 11
	return None if check == 10 else check


def _berlin_procedures(elster: str) -> tuple[tuple[int, ...], ...]:
	"""Section 7.2: the procedure of the tax office and district; both for an office the table does not name."""
	office, district = elster[:4], int(elster[5:8])
	if office in BERLIN_OFFICES_B:
		return (BERLIN_B,)
	if office in BERLIN_EXCEPTIONS:
		exceptions = BERLIN_EXCEPTIONS[office]
		return (BERLIN_B,) if any(low <= district <= high for low, high in exceptions) else (BERLIN_A,)
	return (BERLIN_A, BERLIN_B)


def check_digit_fits(elster: str) -> bool:
	"""Whether the last digit of a 13-digit form is the check digit its state computes (sections 6 and 7)."""
	state = state_of(elster)
	if state is None:
		return False
	body, check = elster[:12], int(elster[12])
	procedure, factors = CHECK_DIGITS[state]
	if procedure == "2":
		return _two(body) == check
	if procedure == "modified 11":
		return _modified_eleven(body, factors) == check
	if procedure == "Berlin":
		return any(_eleven(body, factors) == check for factors in _berlin_procedures(elster))
	return _eleven(body, factors, nrw=procedure == "11 NRW") == check


def mod_11_10(digits: str) -> int:
	"""The check digit of ISO 7064, MOD 11,10, over the given digits (section 2.2 for the identification number)."""
	product = 10
	for digit in digits:
		total = (int(digit) + product) % 10 or 10
		product = (2 * total) % 11
	check = 11 - product
	return 0 if check == 10 else check


def has_vat_id_format(value: str) -> bool:
	"""DE and nine digits, whatever the check digit."""
	return bool(re.fullmatch(r"DE[0-9]{9}", (value or "").replace(" ", "").upper()))


def has_economic_id_format(value: str) -> bool:
	"""DE and nine digits, optionally a hyphen and five digits other than 00000, whatever the check digit."""
	match = re.fullmatch(r"DE[0-9]{9}(?:-([0-9]{5}))?", (value or "").replace(" ", "").upper())
	return bool(match) and match.group(1) != "00000"


def has_tax_id_number_format(value: str) -> bool:
	"""Eleven digits whose first ten hold exactly one digit twice or three times, never three in a row (section 2.2);
	the leading digit and the check digit aside."""
	digits = _digits(value)
	if digits is None or len(digits) != 11:
		return False
	counts = Counter(digits[:10])
	repeated = [digit for digit, count in counts.items() if count > 1]
	if len(repeated) != 1 or counts[repeated[0]] > 3:
		return False
	return repeated[0] * 3 not in digits[:10]


def is_test_tax_id_number(value: str) -> bool:
	"""Only test identification numbers start with 0 (section 2.2)."""
	digits = _digits(value)
	return bool(digits) and digits[0] == "0"


def is_vat_id(value: str) -> bool:
	"""A German USt-IdNr.: DE and nine digits, the last the check digit."""
	match = re.fullmatch(r"DE([0-9]{9})", (value or "").replace(" ", "").upper())
	return bool(match) and mod_11_10(match.group(1)[:8]) == int(match.group(1)[8])


def is_economic_id(value: str) -> bool:
	"""A Wirtschafts-Identifikationsnummer: a valid DE number of nine digits, optionally a hyphen and the five-digit
	distinguishing feature from 00001."""
	match = re.fullmatch(r"(DE[0-9]{9})(?:-([0-9]{5}))?", (value or "").replace(" ", "").upper())
	return bool(match) and is_vat_id(match.group(1)) and match.group(2) != "00000"


def is_tax_id_number(value: str) -> bool:
	"""A steuerliche Identifikationsnummer in form, not a test number, with its check digit."""
	digits = _digits(value)
	return (
		has_tax_id_number_format(value)
		and not is_test_tax_id_number(value)
		and mod_11_10(digits[:10]) == int(digits[10])  # type: ignore[index]
	)


def is_municipality_key(value: str) -> bool:
	"""An Amtlicher Gemeindeschlüssel: eight digits."""
	return bool(re.fullmatch(r"[0-9]{8}", (value or "").strip()))


# Prefixes of VAT numbers that differ from the country code: Greece, and Northern Ireland within the United Kingdom.
VAT_PREFIXES = {"GR": ("EL",), "GB": ("GB", "XI")}
SWISS = re.compile(r"CHE[0-9]{9}(?:MWST|TVA|IVA)?")


def is_foreign_vat_id(value: str, country_code: str) -> bool:
	"""A VAT number of another state: its prefix, then two to thirteen letters or digits; Switzerland in the form
	CHE-123.456.789 MWST (or TVA, IVA)."""
	code = country_code.upper()
	compact = re.sub(r"[\s.-]", "", value or "").upper()
	if code == "DE":
		return False
	if code == "CH":
		return bool(SWISS.fullmatch(compact))
	prefixes = VAT_PREFIXES.get(code, (code,))
	return any(re.fullmatch(rf"{re.escape(prefix)}[0-9A-Z+*]{{2,13}}", compact) for prefix in prefixes)


BLOCKING = "blocking"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
	"""A problem of a number: a code a caller can act on, its severity, and the number it is about."""

	code: str
	severity: str
	value: str = ""


def _tax_number_findings(value: str, state: str | None) -> list[Finding]:
	elster = elster_tax_number(state, value)
	if elster is None:
		digits = _digits(value) or ""
		name = state_name(state)
		if name == "Bayern" and len(digits) == 8:
			return [Finding("tax_number.without_tax_office", BLOCKING, value)]
		if not name and len(digits) != 13:
			return [Finding("tax_number.needs_state", BLOCKING, value)]
		if name:
			return [Finding("tax_number.not_of_state", BLOCKING, value)]
		return [Finding("tax_number.form", BLOCKING, value)]
	found = [
		Finding(f"tax_number.{name.replace(' ', '_')}", BLOCKING, value) for name in formal_problems(elster)
	]
	if not found and not check_digit_fits(elster):
		found.append(Finding("tax_number.check_digit", WARNING, value))
	return found


def validate(
	kind: str, value: str, state: str | None = None, country_code: str | None = None
) -> list[Finding]:
	"""The findings of one number, empty when it is fine. kind is tax_number (with state as name or code, needed for
	the form of the notice), tax_id_number, vat_id, economic_id, foreign_vat_id (with country_code) or
	municipality_key. A blocking finding means the number cannot be right; a warning, that its check digit does not
	fit, which placeholders in sample data also cause."""
	value = (value or "").strip()
	if kind == "tax_number":
		return _tax_number_findings(value, state)
	if kind == "tax_id_number":
		if not has_tax_id_number_format(value):
			return [Finding("tax_id_number.form", BLOCKING, value)]
		if is_test_tax_id_number(value):
			return [Finding("tax_id_number.test", WARNING, value)]
		return [] if is_tax_id_number(value) else [Finding("tax_id_number.check_digit", WARNING, value)]
	if kind == "vat_id":
		if not has_vat_id_format(value):
			return [Finding("vat_id.form", BLOCKING, value)]
		return [] if is_vat_id(value) else [Finding("vat_id.check_digit", WARNING, value)]
	if kind == "economic_id":
		if not has_economic_id_format(value):
			return [Finding("economic_id.form", BLOCKING, value)]
		return [] if is_economic_id(value) else [Finding("economic_id.check_digit", WARNING, value)]
	if kind == "foreign_vat_id":
		if not country_code:
			return [Finding("foreign_vat_id.country", BLOCKING, value)]
		return (
			[]
			if is_foreign_vat_id(value, country_code)
			else [Finding("foreign_vat_id.form", BLOCKING, value)]
		)
	if kind == "municipality_key":
		return [] if is_municipality_key(value) else [Finding("municipality_key.form", BLOCKING, value)]
	raise ValueError(f"unknown kind of number: {kind}")
