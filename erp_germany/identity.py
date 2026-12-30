"""The legal and tax identity of a company on the site: the check before a Company is saved, and the functions other
apps call, by their dotted name at run time, to read it (docs/schnittstellen.md).

Every function takes the day it asks about and refuses an empty or unreadable one; none falls back to today.
Shareholders, establishments, tax registrations and whether an officer is also a shareholder lie on permission level 1
of Company: the functions refuse a user who may not read that level (frappe.PermissionError), unless server code of
another app passes ignore_permissions=True for a purpose of its own and so decides itself who sees the result. What a
printout carries anyway, the particulars of legal_block and the management, every user gets."""

import datetime

import frappe
from frappe import _
from frappe.utils import escape_html, fmt_money, formatdate, getdate, strip_html

from erp_germany import display
from erp_germany import identity_fields as fields
from erp_germany import identity_rules as rules
from erp_germany import legal_block as block

DATE_FIELDS = {"from_date", "to_date", "valid_from", "valid_to"}
CHECK_FIELDS = {
	"is_shareholder",
	"signs_annual_accounts",
	"small_business",
	"permanent_extension",
	"first_day_derived",
}


def _plain(row, table: str) -> dict:
	plain = {}
	for fieldname in fields.ROW_FIELDS[table]:
		value = row.get(fieldname)
		if fieldname in DATE_FIELDS:
			value = getdate(value) if value else None
		elif fieldname in CHECK_FIELDS:
			value = bool(value)
		plain[fieldname] = value
	return plain


def _tables(doc) -> dict[str, list[dict]]:
	return {table: [_plain(row, table) for row in doc.get(table) or []] for table in fields.ROW_FIELDS}


def _company(company: str):
	if not company or not frappe.db.exists("Company", company):
		raise frappe.DoesNotExistError(_("Company {0} not found").format(company))
	return frappe.get_doc("Company", company)


def _day(on) -> datetime.date:
	"""The day a function asks about; an empty or unreadable one is refused rather than taken as today."""
	if isinstance(on, datetime.date):
		return on if not isinstance(on, datetime.datetime) else on.date()
	if not on or not isinstance(on, str):
		frappe.throw(_("A day is needed, such as 2027-01-31."), frappe.ValidationError)
	try:
		return datetime.date.fromisoformat(on.strip()[:10])
	except ValueError:
		frappe.throw(_("{0} is no day; use the form 2027-01-31.").format(on), frappe.ValidationError)


INTERFACE = 1
FUNCTIONS = (
	"legal_identity",
	"officers",
	"officers_between",
	"managing_directors",
	"shareholders",
	"shareholders_between",
	"establishments",
	"establishments_between",
	"tax_registration",
	"vat_id",
	"tax_regime",
	"tax_regimes",
	"is_small_business",
	"legal_block",
	"record_tax_regime",
	"may_read_private",
)


def describe() -> dict:
	"""What another app may rely on: the interface number, which grows only with a change a caller must know about, the
	functions of this module it offers, whether the fields and child tables of the identity exist on Company (they come
	in after_migrate, or earlier with install.ensure_identity_schema) and which tables have the fields of row_fields. It
	never raises, at any point of an install or migrate: before the model sync, or on a half-migrated site, the schema is
	False and a table whose DocType or field is not there yet is left out."""
	from erp_germany import __version__

	def child_field(doctype: str, fieldname: str) -> bool | None:
		if not frappe.db.exists("DocType", doctype):
			return None
		return frappe.get_meta(doctype).has_field(fieldname)

	try:
		schema, row_fields = rules.identity_schema(frappe.get_meta(fields.COMPANY).has_field, child_field)
	except Exception:
		schema, row_fields = False, {fields.FIRST_DAY_DERIVED: []}
	return {
		"app": "erp_germany",
		"version": __version__,
		"interface": INTERFACE,
		"functions": list(FUNCTIONS),
		"schema": schema,
		"row_fields": row_fields,
	}


def may_read_private() -> bool:
	"""Whether the current user may read permission level 1 of Company."""
	return fields.PRIVATE_LEVEL in frappe.get_meta("Company").get_permlevel_access("read")


def _require_private(ignore_permissions: bool) -> None:
	if not ignore_permissions and not may_read_private():
		raise frappe.PermissionError(
			_("Shareholders, establishments and tax registrations of a company need the right to read them.")
		)


def _without_private(rows: list[dict]) -> list[dict]:
	"""The officers without whether they are shareholders, for a user who may not read it."""
	if may_read_private():
		return rows
	return [
		{key: value for key, value in row.items() if key not in fields.PRIVATE_OFFICER_FIELDS} for row in rows
	]


def _text(problem: rules.Problem) -> str:
	return display.message(problem.message, problem.args)


def _clear_changed_first_days(doc) -> None:
	before = doc.get_doc_before_save()
	if before is None:
		return
	for table in fields.FIRST_DAY:
		old = {row.name: _plain(row, table) for row in before.get(table) or []}
		for row in doc.get(table) or []:
			if row.get(fields.FIRST_DAY_DERIVED) and rules.first_day_changed(
				old.get(row.name), _plain(row, table), table
			):
				row.set(fields.FIRST_DAY_DERIVED, 0)


def validate_company(doc, method=None):
	"""doc_events: Company.validate. Fills the ELSTER form of each Steuernummer and refuses an identity that breaks
	the rules of identity_rules. A row whose first day a person changed loses its marker First Day Derived."""
	for row in doc.get("tax_registrations") or []:
		row.update(rules.derive_registration(_plain(row, "tax_registrations")))
	_clear_changed_first_days(doc)
	countries = {row.get("country") for row in doc.get("tax_registrations") or [] if row.get("country")}
	codes = {name: (frappe.db.get_value("Country", name, "code") or "").upper() for name in sorted(countries)}
	found = rules.check_company(doc.get("tax_id"), _tables(doc), codes)
	problems = [_text(problem) for problem in found if not problem.warning]
	warnings = [_text(problem) for problem in found if problem.warning]
	if problems:
		hints = [_("Please also check:"), *warnings] if warnings else []
		frappe.throw("<br>".join([*problems, *hints]), title=_("Legal and Tax: not saved"))
	if warnings:
		frappe.msgprint(
			"<br>".join([_("The company is saved. Please check:"), *warnings]),
			title=_("Saved, please check"),
			indicator="orange",
		)


def vat_id_of(doc) -> str:
	"""The company's own VAT ID without a day: the VAT ID row of the tax registrations that starts last, else ERPNext's
	field tax_id where it holds something in the form of a VAT ID; a Steuernummer typed there is no VAT ID."""
	return rules.newest_vat_id(_tables(doc)["tax_registrations"], doc.get("tax_id"))


def vat_id_by_registrations(company: str) -> bool:
	"""Whether the tax registrations name the company's VAT ID, so that they alone decide it and tax_id does not count."""
	return bool(rules.vat_id_rows(_tables(_company(company))["tax_registrations"]))


def vat_id(company: str, on) -> str:
	"""The company's own VAT ID on the day, for every user, since every invoice prints it: the VAT ID row of the tax
	registrations that holds on the day, else ERPNext's field tax_id where it has the form of a VAT ID, else empty."""
	doc = _company(company)
	return rules.vat_id_on(_tables(doc)["tax_registrations"], doc.get("tax_id"), _day(on))


def legal_identity(company: str) -> dict:
	doc = _company(company)
	identity = {
		"company_name": doc.company_name,
		"legal_form": doc.get("legal_form") or "",
		"legal_form_other": doc.get("legal_form_other") or "",
		"registered_office": doc.get("registered_office") or "",
		"place_of_management": doc.get("place_of_management") or "",
		"share_capital": doc.get("share_capital") or 0,
		"outstanding_contributions": doc.get("outstanding_contributions") or 0,
		"currency": doc.default_currency,
		"business_purpose": doc.get("business_purpose") or "",
		"register_type": doc.get("register_type") or "",
		"register_number": doc.get("register_number") or "",
		"register_court": doc.get("register_court") or "",
		"vat_id": vat_id_of(doc),
	}
	identity.update(
		{fieldname: doc.get(fieldname) or "" for fieldname, _label, _type in fields.FILING_ADDRESS}
	)
	return identity


def _officers(company: str) -> list[dict]:
	return _without_private(_tables(_company(company))["officers"])


def _range(from_date, to_date) -> tuple[datetime.date, datetime.date]:
	start, end = _day(from_date), _day(to_date)
	if end < start:
		frappe.throw(
			display.message("The range ends on {0}, before it starts on {1}.", (end, start)),
			frappe.ValidationError,
		)
	return start, end


def officers(company: str, on, roles: list[str] | None = None) -> list[dict]:
	return rules.officers_on(_officers(company), _day(on), roles)


def officers_between(company: str, from_date, to_date, roles: list[str] | None = None) -> list[dict]:
	"""The officers in office on at least one day from from_date to to_date, both included, by their first day."""
	start, end = _range(from_date, to_date)
	return rules.officers_between(_officers(company), start, end, roles)


def managing_directors(company: str, on) -> list[dict]:
	return rules.managing_directors_on(_officers(company), _day(on))


def shareholders(company: str, on, ignore_permissions: bool = False) -> list[dict]:
	day = _day(on)
	_require_private(ignore_permissions)
	return rules.valid_on(_tables(_company(company))["shareholders"], day, rules.TERM)


def establishments(company: str, on, ignore_permissions: bool = False) -> list[dict]:
	day = _day(on)
	_require_private(ignore_permissions)
	return rules.valid_on(_tables(_company(company))["establishments"], day, rules.TERM)


def shareholders_between(company: str, from_date, to_date, ignore_permissions: bool = False) -> list[dict]:
	"""The shareholders on at least one day from from_date to to_date, both included, by their first day."""
	start, end = _range(from_date, to_date)
	_require_private(ignore_permissions)
	return rules.rows_between(_tables(_company(company))["shareholders"], start, end)


def establishments_between(company: str, from_date, to_date, ignore_permissions: bool = False) -> list[dict]:
	"""The establishments on at least one day from from_date to to_date, both included, by their first day."""
	start, end = _range(from_date, to_date)
	_require_private(ignore_permissions)
	return rules.rows_between(_tables(_company(company))["establishments"], start, end)


def _registration(company: str, kind: str, on, scope: str | None) -> dict | None:
	doc, day = _company(company), _day(on)
	if kind == fields.VAT_ID:
		number = rules.vat_id_on(_tables(doc)["tax_registrations"], doc.get("tax_id"), day)
		return {"kind": fields.VAT_ID, "number": number} if number else None
	return rules.registration_on(_tables(doc)["tax_registrations"], kind, day, scope)


def tax_registration(
	company: str, kind: str, on, scope: str | None = None, ignore_permissions: bool = False
) -> dict | None:
	"""The registration of the kind on the day; a VAT ID, which has no validity period, for every user, the other kinds
	only for a user who may read permission level 1 or with ignore_permissions."""
	_day(on)
	if kind != fields.VAT_ID:
		_require_private(ignore_permissions)
	return _registration(company, kind, on, scope)


def tax_regime(company: str, on) -> dict | None:
	"""The tax regime on the day, or None where no row covers it: unknown, which a caller reports instead of assuming."""
	return rules.regime_on(_tables(_company(company))["tax_regimes"], _day(on))


def tax_regimes(company: str, from_date, to_date) -> list[dict]:
	"""The tax regime rows that cover any day from from_date to to_date, both included, by their first day; a day that
	no row covers is unknown. identity_rules.regime_on(rows, day) gives the row of each day, or None."""
	start, end = _range(from_date, to_date)
	return rules.regimes_between(_tables(_company(company))["tax_regimes"], start, end)


class TaxRegimeRefused(frappe.ValidationError):
	"""A fact record_tax_regime does not record; code says why: tax_regime.nothing, .range, .value, .unknown_days or
	.company_not_saved (the record was fine, the company cannot be saved as it is)."""

	def __init__(self, code: str, message: str):
		super().__init__(message)
		self.code = code


REGIME_MESSAGES = {
	"tax_regime.nothing": "Name at least one of small business, VAT taxation and permanent extension to record.",
	"tax_regime.range": "The range ends on {0}, before it starts on {1}.",
	"tax_regime.value": "{0} is no VAT taxation; use Agreed Consideration or Received Consideration.",
	"tax_regime.unknown_days": "The company states no tax regime for the days from {0}. Enter the tax regime of those days on the company first, under Legal and Tax.",
	"tax_regime.company_not_saved": "The company cannot be saved as it is, so the tax regime was not recorded: {0}",
}
SAVEPOINT = "erp_germany_record_tax_regime"


def _regime_value(value) -> str:
	if value is None:
		return _("no row")
	if isinstance(value, bool):
		return _("Yes") if value else _("No")
	return _(value) if value else _("not stated")


def _change_text(change: rules.RegimeChange) -> str:
	label = _(frappe.get_meta("Company Tax Regime").get_label(change.attribute))
	until = formatdate(change.to_date) if change.to_date else _("open end")
	return _("{0} from {1} to {2}: {3} instead of {4}").format(
		label, formatdate(change.from_date), until, _regime_value(change.new), _regime_value(change.old)
	)


def _apply(doc, planned: list[dict]) -> None:
	existing = {row.name: row for row in doc.get("tax_regimes") or []}
	kept = {row["name"] for row in planned if row.get("name")}
	for name, row in existing.items():
		if name not in kept:
			doc.remove(row)
	for row in planned:
		values_of_row = {key: value for key, value in row.items() if key != "name"}
		if row.get("name"):
			existing[row["name"]].update(values_of_row)
		else:
			doc.append("tax_regimes", values_of_row)
	doc.tax_regimes.sort(key=lambda row: getdate(row.from_date))
	for index, row in enumerate(doc.tax_regimes, start=1):
		row.idx = index


def record_tax_regime(
	company: str,
	from_date,
	to_date=None,
	*,
	reason: str,
	small_business: bool | None = None,
	vat_taxation: str | None = None,
	permanent_extension: bool | None = None,
	ignore_permissions: bool = False,
) -> dict:
	"""The one way for another app to write the identity: record that the attributes it names hold from from_date to
	to_date (none: from from_date on), over whatever the rows stated for those days (identity_rules.record_regime), and
	save the company with all its checks. reason names the fact, such as the filing and its date; it goes with every
	changed stretch into a comment on the company. The caller needs the right to write the company unless it passes
	ignore_permissions=True and answers for the record itself. A refused record raises TaxRegimeRefused with its code;
	a failed save is rolled back to a savepoint, so the caller's own work in the transaction stays. Returns whether
	anything changed, the changed stretches and the rows that cover the range afterwards."""
	if not (reason or "").strip():
		raise ValueError(
			"record_tax_regime needs the reason: the fact it records, such as the filing and its date"
		)
	doc = _company(company)
	if not ignore_permissions:
		doc.check_permission("write")
	start = _day(from_date)
	end = _day(to_date) if to_date not in (None, "") else None
	rows = [{**_plain(row, "tax_regimes"), "name": row.name} for row in doc.get("tax_regimes") or []]
	values = {
		"small_business": small_business,
		"vat_taxation": vat_taxation,
		"permanent_extension": permanent_extension,
	}
	try:
		planned, changes = rules.record_regime(rows, start, end, values)
	except rules.RegimeRefused as refused:
		raise _refusal(refused.code, *refused.args_of_message) from None
	warnings: list[str] = []
	if changes:
		messages = len(frappe.local.message_log)
		frappe.db.savepoint(SAVEPOINT)
		try:
			_apply(doc, planned)
			doc.save(ignore_permissions=ignore_permissions)
		except frappe.ValidationError as error:
			frappe.db.rollback(save_point=SAVEPOINT)
			del frappe.local.message_log[messages:]
			raise _refusal("tax_regime.company_not_saved", strip_html(str(error))) from None
		# Warnings of the save about other rows belong to the caller's result, not to its user's screen.
		warnings = [_message_text(entry) for entry in frappe.local.message_log[messages:]]
		del frappe.local.message_log[messages:]
		doc.add_comment(
			"Comment",
			"<br>".join(
				[
					escape_html(reason.strip()),
					*(escape_html(_change_text(change)) for change in changes),
				]
			),
		)
		frappe.db.release_savepoint(SAVEPOINT)
	return {
		"changed": bool(changes),
		"company_warnings": warnings,
		"changes": [
			{
				"from_date": change.from_date,
				"to_date": change.to_date,
				"attribute": change.attribute,
				"old": change.old,
				"new": change.new,
			}
			for change in changes
		],
		"rows": rules.regimes_between(_tables(doc)["tax_regimes"], start, end),
	}


def _message_text(entry) -> str:
	"""The text of an entry of Frappe's message log, which holds JSON or plain text."""
	try:
		message = frappe.parse_json(entry)
	except ValueError:
		message = entry
	return strip_html(message.get("message", "") if isinstance(message, dict) else str(message))


def _refusal(code: str, *args) -> TaxRegimeRefused:
	return TaxRegimeRefused(code, display.message(REGIME_MESSAGES[code], args))


def is_small_business(company: str, on) -> bool | None:
	"""True or False where a row covers the day; None where the regime of the day is unknown."""
	return rules.small_business_on(_tables(_company(company))["tax_regimes"], _day(on))


def legal_block(company: str, on, lang: str | None = None) -> dict:
	"""The particulars for business letters and invoices, for every user: they are printed on every document. The
	Steuernummer is the one for VAT, else the one for all taxes, as an invoice names it."""
	identity = legal_identity(company)
	day = _day(on)
	identity["vat_id"] = vat_id(company, day)
	registration = _registration(company, fields.TAX_NUMBER, day, "VAT")
	in_office = rules.officers_on(_tables(_company(company))["officers"], day)

	def translate(text: str) -> str:
		return _(text, lang=lang)

	def money(amount: float) -> str:
		return fmt_money(amount, currency=identity["currency"])

	return block.build(identity, in_office, registration["number"] if registration else "", translate, money)


def erp_germany_legal_block(company: str, on, lang: str | None = None) -> dict:
	"""legal_block for print formats (jinja.methods)."""
	return legal_block(company, on, lang)
