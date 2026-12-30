"""The checks of a company's legal and tax identity before it is saved, on plain rows: dictionaries with the fields of
the child tables, dates as datetime.date. Each problem is an English message with numbered placeholders, which the
site translates."""

import re
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from erp_germany import identity_fields as fields
from erp_germany import tax_ids
from erp_germany.periods import Period, change_days, overlapping_pairs, valid_between, valid_on

Row = dict


@dataclass(frozen=True)
class Problem:
	"""A problem refuses saving; a warning only tells the user, such as a check digit that does not fit, because
	placeholder numbers like DE123456789 have the right form but no valid check digit."""

	message: str
	args: tuple = ()
	warning: bool = False


# The message of each finding of erp_germany.tax_ids.validate: {0} the row, {1} the table, {2} the number, {3} the
# federal state.
MESSAGES = {
	"check_digit": "Row {0} of {1}: the check digit of {2} does not fit; please check the number.",
	"economic_id.form": "Row {0} of {1}: {2} is no Wirtschafts-Identifikationsnummer (DE, nine digits, optionally -00001).",
	"vat_id.form": "Row {0} of {1}: {2} is no German VAT ID (DE and nine digits).",
	"tax_id_number.form": "Row {0} of {1}: {2} is no steuerliche Identifikationsnummer (eleven digits, one digit twice or three times among the first ten, never three in a row).",
	"tax_id_number.test": "Row {0} of {1}: {2} starts with 0, which only test identification numbers do.",
	"tax_number.needs_state": "Row {0} of {1}: a Steuernummer in the form of the notice needs its federal state; the 13-digit form does not.",
	"tax_number.not_of_state": "Row {0} of {1}: {2} is no Steuernummer of {3}.",
	"tax_number.form": "Row {0} of {1}: {2} is no Steuernummer.",
	"tax_number.without_tax_office": "Row {0} of {1}: {2} lacks the number of the tax office; enter the 13-digit form or the form with the tax office, such as 181/815/08155.",
	"tax_number.district": "Row {0} of {1}: the district of the Steuernummer {2} is not allowed (000, 998, 999, or below 100 in the states of the Bavarian group).",
	"tax_number.personal_number": "Row {0} of {1}: the personal number of the Steuernummer {2} is not allowed.",
	"foreign_vat_id.country": "Row {0} of {1}: a foreign VAT ID needs its country.",
	"foreign_vat_id.form": "Row {0} of {1}: {2} is no VAT ID of {3}.",
	"municipality_key.form": "Row {0} of {1}: the Amtlicher Gemeindeschlüssel has eight digits.",
}
CHECK_DIGIT = MESSAGES["check_digit"]
ECONOMIC_FORMAT = MESSAGES["economic_id.form"]
TAX_ID_FORMAT = MESSAGES["tax_id_number.form"]
TEST_TAX_ID = MESSAGES["tax_id_number.test"]
NEEDS_STATE = MESSAGES["tax_number.needs_state"]
NOT_OF_STATE = MESSAGES["tax_number.not_of_state"]
NO_TAX_NUMBER = MESSAGES["tax_number.form"]
WITHOUT_TAX_OFFICE = MESSAGES["tax_number.without_tax_office"]
FORMAL = {
	"district": MESSAGES["tax_number.district"],
	"personal number": MESSAGES["tax_number.personal_number"],
}


def _problems(findings, number: int, label: str, other: str = "") -> list[Problem]:
	"""The findings of tax_ids.validate as messages of a row."""
	found = []
	for finding in findings:
		code = "check_digit" if finding.code.endswith(".check_digit") else finding.code
		found.append(
			Problem(
				MESSAGES[code],
				(number, label, finding.value, other),
				warning=finding.severity == tax_ids.WARNING,
			)
		)
	return found


def check_tax_number(value: str, state: str | None, number: int, label: str) -> list[Problem]:
	"""A Steuernummer in the form of the notice of its state or in the 13-digit form: the formal checks of the ELSTER
	document refuse, a check digit that does not fit warns."""
	return _problems(tax_ids.validate("tax_number", value, state=state), number, label, state or "")


def check_tax_id_number(value: str, number: int, label: str) -> list[Problem]:
	return _problems(tax_ids.validate("tax_id_number", value), number, label)


def period(start: str, end: str) -> Callable[[Row], Period | None]:
	def of(row: Row) -> Period | None:
		return Period(row[start], row.get(end)) if row.get(start) else None

	return of


TERM = period("from_date", "to_date")
VALIDITY = period("valid_from", "valid_to")


def _name(value: str | None) -> str:
	return " ".join((value or "").split()).casefold()


def _compact(value: str | None) -> str:
	return re.sub(r"[\s/.-]", "", value or "").upper()


def _office(row: Row) -> str:
	"""The tax office of a Steuernummer: its number from the 13-digit form, else the name as entered."""
	elster = tax_ids.elster_tax_number(row.get("state"), row.get("number") or "")
	return tax_ids.tax_office_number(elster) if elster else _name(row.get("tax_office"))


def _registration_key(row: Row) -> tuple:
	"""Steuernummern clash per tax office and scope, so several offices or establishments may each hold one; every
	W-IdNr. is its own key, since each activity has its own suffix; foreign VAT IDs clash per country."""
	kind = row.get("kind")
	if kind == fields.TAX_NUMBER:
		return (kind, row.get("scope") or fields.ALL_TAXES, _office(row))
	if kind == fields.ECONOMIC_ID:
		return (kind, None, _compact(row.get("number")))
	return (kind, None, row.get("country") if kind == fields.FOREIGN_VAT_ID else None)


def _registrations_clash(first: Hashable, second: Hashable) -> bool:
	"""Two Steuernummern of one tax office clash when their scopes are equal or one covers all taxes."""
	(kind, scope, where), (other_kind, other_scope, other_where) = first, second  # type: ignore[misc]
	if (kind, where) != (other_kind, other_where):
		return False
	return scope == other_scope or fields.ALL_TAXES in (scope, other_scope) or kind != fields.TAX_NUMBER


# Per table: the period of a row, the key two rows must not share at once, and how keys clash.
OVERLAPS: dict[str, tuple[Callable, Callable, Callable | None]] = {
	"officers": (TERM, lambda row: (_name(row.get("officer_name")), row.get("role")), None),
	"shareholders": (TERM, lambda row: _name(row.get("shareholder_name")), None),
	"establishments": (TERM, lambda row: (row.get("municipality_key") or "").strip(), None),
	"tax_registrations": (VALIDITY, _registration_key, _registrations_clash),
	"tax_regimes": (TERM, lambda row: "", None),
}


def _reversed(table: str, rows: Sequence[Row], span: Callable) -> list[Problem]:
	return [
		Problem("Row {0} of {1}: the end lies before the start.", (number, fields.TABLES[table][1]))
		for number, row in enumerate(rows, 1)
		if (found := span(row)) is not None and found.is_reversed()
	]


def check_periods(tables: dict[str, Sequence[Row]]) -> list[Problem]:
	problems = []
	for table, (span, key, clash) in OVERLAPS.items():
		rows = tables.get(table) or []
		problems += _reversed(table, rows, span)
		problems += [
			Problem("Rows {0} and {1} of {2} overlap in time.", (first, second, fields.TABLES[table][1]))
			for first, second in overlapping_pairs(rows, span, key, clash)
		]
	return problems


def check_shares(shareholders: Sequence[Row]) -> list[Problem]:
	"""The shares that hold at the same time add up to at most 100 percent."""
	for day in change_days(shareholders, TERM):
		total = sum(float(row.get("percent") or 0) for row in valid_on(shareholders, day, TERM))
		if total > 100.005:
			return [
				Problem("On {0} the shares add up to {1} percent, more than 100.", (day, round(total, 2)))
			]
	return []


def derive_registration(row: Row) -> dict:
	"""What the site fills in a tax registration itself: the 13-digit form, the tax office number and, where the
	13-digit form was entered without one, the federal state; empty for the other kinds or a number that does not fit."""
	if row.get("kind") != fields.TAX_NUMBER:
		return {"elster_number": "", "tax_office_number": ""}
	elster = tax_ids.elster_tax_number(row.get("state"), row.get("number") or "")
	derived = {
		"elster_number": elster or "",
		"tax_office_number": tax_ids.tax_office_number(elster) if elster else "",
	}
	if elster and not row.get("state"):
		derived["state"] = tax_ids.state_of(elster)
	return derived


def check_registrations(rows: Sequence[Row], country_codes: dict[str, str]) -> list[Problem]:
	"""The format of each registration's number; country_codes maps a country to its two-letter code."""
	label = fields.TABLES["tax_registrations"][1]
	problems = []
	for number, row in enumerate(rows, 1):
		kind, value = row.get("kind"), (row.get("number") or "").strip()
		if kind == fields.TAX_NUMBER:
			problems += check_tax_number(value, row.get("state"), number, label)
		elif kind == fields.VAT_ID:
			problems += _problems(tax_ids.validate("vat_id", value), number, label)
		elif kind == fields.ECONOMIC_ID:
			problems += _problems(tax_ids.validate("economic_id", value), number, label)
		elif kind == fields.FOREIGN_VAT_ID:
			code = country_codes.get(row.get("country") or "", "")
			findings = tax_ids.validate("foreign_vat_id", value, country_code=code)
			problems += _problems(findings, number, label, row.get("country") or "")
	return problems


def check_people(shareholders: Sequence[Row], establishments: Sequence[Row]) -> list[Problem]:
	problems = []
	label = fields.TABLES["shareholders"][1]
	for number, row in enumerate(shareholders, 1):
		if row.get("tax_id_number"):
			problems += check_tax_id_number(row["tax_id_number"], number, label)
		if row.get("economic_id"):
			problems += _problems(tax_ids.validate("economic_id", row["economic_id"]), number, label)
		if row.get("tax_number"):
			problems += check_tax_number(row["tax_number"], row.get("tax_number_state"), number, label)
	label = fields.TABLES["establishments"][1]
	for number, row in enumerate(establishments, 1):
		problems += _problems(
			tax_ids.validate("municipality_key", row.get("municipality_key") or ""), number, label
		)
	return problems


def check_officers(officers: Sequence[Row]) -> list[Problem]:
	"""A partner that is a company names its registered office, as business letters must print it."""
	label = fields.TABLES["officers"][1]
	return [
		Problem("Row {0} of {1}: a partner that is a company needs its registered office.", (number, label))
		for number, row in enumerate(officers, 1)
		if row.get("officer_kind") == fields.FIRM and not (row.get("firm_registered_office") or "").strip()
	]


def looks_like_vat_id(value: str | None) -> bool:
	"""Whether a value has the form of a VAT ID of any state: two letters, then two to thirteen letters or digits with
	at least one digit; a Steuernummer typed into ERPNext's field tax_id does not."""
	compact = _compact(value)
	return bool(re.fullmatch(r"[A-Z]{2}[0-9A-Z+*]{2,13}", compact)) and any(
		char.isdigit() for char in compact
	)


def check_vat_id(tax_id: str | None) -> list[Problem]:
	"""A German USt-IdNr. in ERPNext's field tax_id; anything not starting with DE is left as it is."""
	value = (tax_id or "").replace(" ", "").upper()
	if not value.startswith("DE"):
		return []
	if not tax_ids.has_vat_id_format(value):
		return [Problem("{0} is no German VAT ID (DE and nine digits).", (tax_id,))]
	if not tax_ids.is_vat_id(value):
		return [
			Problem(
				"The check digit of the VAT ID {0} does not fit; please check the number.", (tax_id,), True
			)
		]
	return []


def vat_id_rows(rows: Sequence[Row]) -> list[Row]:
	return [row for row in rows if row.get("kind") == fields.VAT_ID and (row.get("number") or "").strip()]


def vat_id_on(rows: Sequence[Row], tax_id: str | None, day: date) -> str:
	"""The company's own VAT ID on the day. Once the tax registrations hold a VAT ID row, the rows alone decide: the one
	that holds on the day, else none, so a VAT ID is never printed before it was granted. Without any VAT ID row,
	ERPNext's field tax_id where it has the form of a VAT ID, else empty."""
	found = vat_id_rows(rows)
	if found:
		row = registration_on(found, fields.VAT_ID, day)
		return row["number"].strip() if row else ""
	value = (tax_id or "").strip()
	return value if looks_like_vat_id(value) else ""


def newest_vat_id(rows: Sequence[Row], tax_id: str | None) -> str:
	"""The company's own VAT ID without a day: that of the VAT ID row that starts last; tax_id as in vat_id_on only
	without any VAT ID row."""
	found = vat_id_rows(rows)
	if found:
		dated = [row for row in found if row.get("valid_from")]
		return max(dated, key=lambda row: row["valid_from"])["number"].strip() if dated else ""
	value = (tax_id or "").strip()
	return value if looks_like_vat_id(value) else ""


def check_vat_id_conflict(tax_id: str | None, rows: Sequence[Row]) -> list[Problem]:
	"""ERPNext's field tax_id and the VAT ID rows must not name two different VAT IDs: where tax_id has the form of a VAT
	ID and matches none of the rows, saving is refused instead of one silently winning."""
	numbers = {_compact(row["number"]) for row in vat_id_rows(rows)}
	if not numbers or not looks_like_vat_id(tax_id) or _compact(tax_id) in numbers:
		return []
	return [
		Problem(
			"The field Tax ID holds the VAT ID {0}, the tax registrations name {1}; enter the same number or clear Tax ID.",
			(tax_id, ", ".join(sorted(numbers))),
		)
	]


def check_company(
	tax_id: str | None, tables: dict[str, Sequence[Row]], country_codes: dict[str, str]
) -> list[Problem]:
	"""Every problem of a company's identity, in the order of the form."""
	return [
		*check_vat_id(tax_id),
		*check_vat_id_conflict(tax_id, tables.get("tax_registrations") or []),
		*check_periods(tables),
		*check_officers(tables.get("officers") or []),
		*check_shares(tables.get("shareholders") or []),
		*check_people(tables.get("shareholders") or [], tables.get("establishments") or []),
		*check_registrations(tables.get("tax_registrations") or [], country_codes),
	]


def officers_on(rows: Sequence[Row], day: date, roles: Sequence[str] | None = None) -> list[Row]:
	found = valid_on(rows, day, TERM)
	return [row for row in found if roles is None or row.get("role") in roles]


def managing_directors_on(rows: Sequence[Row], day: date) -> list[Row]:
	"""The management on the day: managing directors, then the chair of the executive board, then its members."""
	order = {fields.MANAGING_DIRECTOR: 0, fields.BOARD_CHAIR: 1, fields.BOARD_MEMBER: 2}
	found = officers_on(rows, day, tuple(order))
	return sorted(found, key=lambda row: order[row["role"]])


def registration_on(rows: Sequence[Row], kind: str, day: date, scope: str | None = None) -> Row | None:
	"""The registration of the kind on the day, the first in the table where several hold. For a Steuernummer with a
	scope: the row of exactly that scope, else the row for all taxes; without a scope: the row for all taxes, else the
	first."""
	found = [row for row in valid_on(rows, day, VALIDITY) if row.get("kind") == kind]
	if kind != fields.TAX_NUMBER or not found:
		return found[0] if found else None
	for wanted in (scope or fields.ALL_TAXES, fields.ALL_TAXES):
		for row in found:
			if (row.get("scope") or fields.ALL_TAXES) == wanted:
				return row
	return None if scope else found[0]


def regime_on(rows: Sequence[Row], day: date) -> Row | None:
	"""The tax regime on the day; None where no row covers it, which means unknown, not 'none'."""
	found = valid_on(rows, day, TERM)
	return found[0] if found else None


def rows_between(rows: Sequence[Row], start: date, end: date | None) -> list[Row]:
	"""The rows whose term covers at least one day from start to end (no end: without limit), by their first day."""
	return sorted(valid_between(rows, start, end, TERM), key=lambda row: row["from_date"])


def officers_between(
	rows: Sequence[Row], start: date, end: date | None, roles: Sequence[str] | None = None
) -> list[Row]:
	return [row for row in rows_between(rows, start, end) if roles is None or row.get("role") in roles]


def regimes_between(rows: Sequence[Row], start: date, end: date | None) -> list[Row]:
	"""The tax regimes that cover at least one day from start to end, by their first day. A day of the range that none
	of them covers is unknown; regime_on on the result tells it for each day."""
	return rows_between(rows, start, end)


REGIME_ATTRIBUTES = ("small_business", "vat_taxation", "permanent_extension")


class RegimeRefused(ValueError):
	"""Why a fact cannot be recorded in the tax regime: a code a caller can act on and the values of its message."""

	def __init__(self, code: str, *args):
		super().__init__(code, *args)
		self.code = code
		self.args_of_message = args


@dataclass(frozen=True)
class RegimeChange:
	"""A stretch of days on which an attribute of the tax regime changed: from its first to its last day (None: without
	limit), the old value (None: no row covered those days) and the new one."""

	from_date: date
	to_date: date | None
	attribute: str
	old: object
	new: object


def _day_before(day: date) -> date:
	return day - timedelta(days=1)


def _day_after(day: date) -> date:
	return day + timedelta(days=1)


def _gaps(rows: Sequence[Row], start: date, end: date | None) -> list[tuple[date, date | None]]:
	"""The stretches from start to end that no row covers, each from its first to its last day (None: without limit)."""
	gaps, day = [], start
	for row in rows_between(rows, start, end):
		if row["from_date"] > day:
			gaps.append((day, _day_before(row["from_date"])))
		if row.get("to_date") is None:
			return gaps
		day = max(day, _day_after(row["to_date"]))
		if end is not None and day > end:
			return gaps
	gaps.append((day, end))
	return gaps


def _same_regime(first: Row, second: Row) -> bool:
	return all(first.get(name) == second.get(name) for name in REGIME_ATTRIBUTES)


def _merge(rows: list[Row], made: set[int]) -> list[Row]:
	"""Rows in order of their first day, with two rows that this record made (created, or split off a row) joined where
	one ends the day before the other starts and both state the same; a row the record did not make is never joined,
	so a row the user entered on its own stays. The joined row is the earlier one, with its name if it has one."""
	merged: list[Row] = []
	for row in rows:
		previous = merged[-1] if merged else None
		if (
			previous is not None
			and id(previous) in made
			and id(row) in made
			and previous.get("to_date") is not None
			and _day_after(previous["to_date"]) == row["from_date"]
			and _same_regime(previous, row)
		):
			previous["to_date"] = row.get("to_date")
			continue
		merged.append(row)
	return merged


def _first_day_set(row: Row) -> None:
	"""A piece whose first day the record set: that day is no derived one."""
	if fields.FIRST_DAY_DERIVED in row:
		row[fields.FIRST_DAY_DERIVED] = False


def first_day_changed(before: Row | None, after: Row, table: str) -> bool:
	"""Whether a person changed the first day of an existing row, which clears its marker First Day Derived."""
	field = fields.FIRST_DAY[table]
	return before is not None and before.get(field) != after.get(field)


def _refuse_wrong(start: date, end: date | None, values: dict) -> dict:
	values = {name: value for name, value in values.items() if value is not None}
	if not values:
		raise RegimeRefused("tax_regime.nothing")
	if end is not None and end < start:
		raise RegimeRefused("tax_regime.range", end, start)
	if set(values) - set(REGIME_ATTRIBUTES):
		raise ValueError(f"no attribute of the tax regime: {sorted(set(values) - set(REGIME_ATTRIBUTES))}")
	if "vat_taxation" in values and values["vat_taxation"] not in fields.VAT_TAXATION:
		raise RegimeRefused("tax_regime.value", values["vat_taxation"])
	return {name: bool(value) if name != "vat_taxation" else value for name, value in values.items()}


def record_regime(
	rows: Sequence[Row], start: date, end: date | None, values: dict
) -> tuple[list[Row], list[RegimeChange]]:
	"""The tax regime rows after recording that the values hold from start to end (no end: from start on), and every
	stretch of days whose value changed. The record applies to its range for the attributes it names, whatever the rows
	stated before: a row that reaches into the range from before or beyond it is split at its edge and keeps its values
	outside; a row inside takes the values; days no row covers get a new row, which needs all three attributes
	(tax_regime.unknown_days otherwise), since nothing can be invented. Attributes not named and days outside the range
	keep what they were. A row keeps its name where it keeps its first day; rows without a name are new. Nothing changed
	when the list of changes is empty."""
	values = _refuse_wrong(start, end, values)
	gaps = _gaps(rows, start, end)
	if gaps and set(values) != set(REGIME_ATTRIBUTES):
		raise RegimeRefused("tax_regime.unknown_days", gaps[0][0])
	affected = rows_between(rows, start, end)
	affected_ids = {id(row) for row in affected}
	result: list[Row] = []
	made: set[int] = set()
	changes: list[RegimeChange] = []
	for row in rows:
		if id(row) not in affected_ids:
			result.append(dict(row))
			continue
		inside = dict(row)
		pieces = []
		if row["from_date"] < start:
			before = dict(row)
			before["to_date"] = _day_before(start)
			pieces.append(before)
			inside = {key: value for key, value in row.items() if key != "name"}
			inside["from_date"] = start
			_first_day_set(inside)
		if end is not None and (row.get("to_date") is None or row["to_date"] > end):
			inside["to_date"] = end
			after = {key: value for key, value in row.items() if key != "name"}
			after["from_date"] = _day_after(end)
			_first_day_set(after)
			pieces.append(after)
		for name, value in values.items():
			if row.get(name) != value:
				changes.append(
					RegimeChange(inside["from_date"], inside.get("to_date"), name, row.get(name), value)
				)
		inside.update(values)
		pieces.append(inside)
		result.extend(pieces)
		if len(pieces) > 1:
			made.update(id(piece) for piece in pieces)
	for first_day, last_day in gaps:
		new = {"from_date": first_day, "to_date": last_day, **values}
		result.append(new)
		made.add(id(new))
		changes.extend(RegimeChange(first_day, last_day, name, None, value) for name, value in values.items())
	if not changes:
		return [dict(row) for row in rows], []
	result.sort(key=lambda row: row["from_date"])
	changes.sort(key=lambda change: (change.from_date, REGIME_ATTRIBUTES.index(change.attribute)))
	return _merge(result, made), changes


def small_business_on(rows: Sequence[Row], day: date) -> bool | None:
	"""Whether the company is a small business on the day; None when no row covers the day."""
	regime = regime_on(rows, day)
	return None if regime is None else bool(regime.get("small_business"))


def identity_schema(
	company_has_field: Callable[[str], bool], child_has_field: Callable[[str, str], bool | None]
) -> tuple[bool, dict[str, list[str]]]:
	"""Whether the identity is complete on the site, and the tables that have each field of row_fields. child_has_field
	answers None for a child DocType that does not exist yet, such as before the model sync."""
	present = {
		table: child_has_field(doctype, fields.FIRST_DAY_DERIVED)
		for table, (doctype, _label) in fields.TABLES.items()
	}
	schema = all(present[table] is not None for table in fields.TABLES) and all(
		company_has_field(table) for table in fields.TABLES
	)
	return schema, {fields.FIRST_DAY_DERIVED: [table for table, has in present.items() if has]}
