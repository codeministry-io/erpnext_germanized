"""The German baseline without a site: the settings every German company needs, each an item that can be switched
off, and the changes each item would make, planned from what the site holds. Nothing here writes; the site applies the
changes only when a user asks for it (erp_germany.baseline)."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date

from erp_germany import identity_fields as fields
from erp_germany.terms import Term

ROLE = "Voucher Deleter"
# The code lists of units in the order eu_einvoice reads them: Recommendation 20, Recommendation 21, and the EN 16931
# list of units that eu_einvoice imports on install.
UNIT_CODE_LISTS = (
	"urn:xoev-de:kosit:codeliste:rec20",
	"urn:xoev-de:kosit:codeliste:rec21",
	"urn:cef.eu:names:identifier:Unit",
)
CALENDAR = "Day(s) after invoice date"


@dataclass(frozen=True)
class Item:
	key: str
	title: str
	description: str


ITEMS = (
	Item(
		"rounding",
		"Commercial rounding",
		"System Settings round half away from zero, as German tax law and commercial practice expect. Change this before the first posting.",
	),
	Item(
		"immutable_ledger",
		"Immutable ledger",
		"Accounts Settings keep every ledger entry: a cancelled voucher is reversed, not deleted, and deleting a voucher deletes no ledger entries.",
	),
	Item(
		"fiscal_years",
		"Fiscal years",
		"Calendar years as fiscal years for the year of the day the preview shows and the next.",
	),
	Item(
		"unit_codes",
		"Unit codes for e-invoices",
		"The codes of UN/ECE Recommendation 20 at the usual units of measure, which e-invoices name; needs an imported code list of units.",
	),
	Item(
		"payment_terms",
		"Payment terms",
		"The payment terms Sofort ohne Abzug, 7 Tage netto, 14 Tage netto and 30 Tage netto with a text for the invoice.",
	),
	Item(
		"protect_attachments",
		"Protected attachments",
		"Attachments of submitted vouchers cannot be deleted.",
	),
	Item(
		"delete_rights",
		"Delete rights for vouchers",
		"Only the role Voucher Deleter may delete vouchers, and only those its user may read through other roles, User Permissions per company included: deleting a voucher needs the right to read it, for every user. Frappe never deletes a submitted voucher; a cancelled one can still be deleted while the immutable ledger is off. Nobody can delete vouchers until the role is assigned.",
	),
	Item(
		"private_rights",
		"Rights on personal and tax data",
		"Shareholders, establishments and tax registrations of a company lie on permission level 1 of Company; where no role may read that level, Accounts Manager and System Manager get read and write on it.",
	),
	Item(
		"derived_first_days",
		"Derived first days",
		"Rows of the legal and tax identity whose first day an app derived when it took values over. A person confirms each on the company by unticking First Day Derived, or corrects the first day. Nothing is applied here.",
	),
)
KEYS = tuple(item.key for item in ITEMS)
# Who may open the page and its preview, and who may apply it.
READERS = ("System Manager", "Accounts Manager")
APPLIERS = ("System Manager",)

# Single settings and the value each settings item sets.
SETTINGS = {
	"rounding": (("System Settings", "rounding_method", "Commercial Rounding"),),
	"immutable_ledger": (
		("Accounts Settings", "enable_immutable_ledger", 1),
		("Accounts Settings", "delete_linked_ledger_entries", 0),
	),
}

# Units of ERPNext and their codes of UN/ECE Recommendation 20.
UNIT_CODES = {
	"Nos": "H87",
	"Unit": "C62",
	"Second": "SEC",
	"Minute": "MIN",
	"Hour": "HUR",
	"Day": "DAY",
	"Week": "WEE",
	"Gram": "GRM",
	"Kg": "KGM",
	"Tonne": "TNE",
	"Millimeter": "MMT",
	"Centimeter": "CMT",
	"Meter": "MTR",
	"Kilometer": "KMT",
	"Square Meter": "MTK",
	"Cubic Meter": "MTQ",
	"Litre": "LTR",
	"Pair": "PR",
	"Set": "SET",
}

# Payment terms: name, days after the invoice date, text for the invoice.
PAYMENT_TERMS = (
	("Sofort ohne Abzug", 0, "Zahlbar sofort ohne Abzug."),
	("7 Tage netto", 7, "Zahlbar innerhalb von 7 Tagen ohne Abzug."),
	("14 Tage netto", 14, "Zahlbar innerhalb von 14 Tagen ohne Abzug."),
	("30 Tage netto", 30, "Zahlbar innerhalb von 30 Tagen ohne Abzug."),
)

# Vouchers of ERPNext and HRMS that post to the ledger; other apps add theirs through the hook
# erp_germany_booked_documents.
BOOKED = (
	"Sales Invoice",
	"Purchase Invoice",
	"POS Invoice",
	"Journal Entry",
	"Payment Entry",
	"Period Closing Voucher",
	"Exchange Rate Revaluation",
	"Invoice Discounting",
	"Dunning",
	"Asset Capitalization",
	"Asset Value Adjustment",
	"Asset Repair",
	"Expense Claim",
	"Bank Transaction",
)


@dataclass(frozen=True)
class Change:
	"""One change: what it acts on and a text for the preview, the English template and its arguments."""

	action: str
	target: tuple
	message: str
	args: tuple = ()


@dataclass
class Plan:
	key: str
	available: bool = True
	reason: str = ""
	changes: list[Change] = field(default_factory=list)


ROUNDING_WARNING = (
	"The site already has ledger entries; amounts posted from now on round differently from those before."
)


def plan_settings(
	key: str, current: Mapping[tuple[str, str], object], has_ledger_entries: bool = False
) -> Plan:
	"""current maps (settings, field) to the value on the site; a setting the site lacks makes the item unavailable. A
	change of the rounding on a site that already posts carries a warning."""
	plan = Plan(key)
	for doctype, fieldname, target in SETTINGS[key]:
		if (doctype, fieldname) not in current:
			return Plan(key, False, "The site lacks a setting of this item.")
		value = current[(doctype, fieldname)]
		if str(value if value is not None else "") != str(target):
			plan.changes.append(
				Change(
					"set",
					(doctype, fieldname, target),
					"{0}: {1} from {2} to {3}",
					(Term(doctype), fieldname, value, target),
				)
			)
	if key == "rounding" and plan.changes and has_ledger_entries:
		plan.changes.insert(0, Change("note", (), ROUNDING_WARNING))
	return plan


def plan_fiscal_years(existing: Sequence[Mapping], today: date) -> Plan:
	"""A calendar year as fiscal year for this year and the next, unless one exists or another fiscal year covers part
	of it; existing holds name, year_start_date and year_end_date as dates."""
	plan = Plan("fiscal_years")
	for year in (today.year, today.year + 1):
		start, end = date(year, 1, 1), date(year, 12, 31)
		if any(row["year_start_date"] == start and row["year_end_date"] == end for row in existing):
			continue
		clash = [
			row["name"] for row in existing if row["year_start_date"] <= end and start <= row["year_end_date"]
		]
		if clash:
			plan.changes.append(
				Change(
					"note",
					(str(year),),
					"{0} is not created: the fiscal year {1} covers part of it.",
					(year, clash[0]),
				)
			)
			continue
		plan.changes.append(Change("create", (str(year), start, end), "Create the fiscal year {0}.", (year,)))
	return plan


def plan_unit_codes(
	has_code_list: bool, units: Iterable[str], codes: Mapping[str, str], linked: Iterable[str]
) -> Plan:
	"""codes maps a code of the list to its Common Code; linked are the units that already have a code of the list."""
	if not has_code_list:
		return Plan(
			"unit_codes",
			False,
			"Import a code list of units first; eu_einvoice brings the EN 16931 list on install.",
		)
	plan = Plan("unit_codes")
	units, done = set(units), set(linked)
	for unit, code in UNIT_CODES.items():
		if unit in units and unit not in done and code in codes:
			plan.changes.append(
				Change("link", (codes[code], unit), "Unit {0} gets the code {1}.", (Term(unit), code))
			)
	return plan


def plan_payment_terms(terms: Iterable[str], templates: Iterable[str]) -> Plan:
	plan = Plan("payment_terms")
	terms, templates = set(terms), set(templates)
	for name, days, text in PAYMENT_TERMS:
		if name not in terms:
			plan.changes.append(Change("term", (name, days, text), "Create the payment term {0}.", (name,)))
		if name not in templates:
			plan.changes.append(
				Change("template", (name, days, text), "Create the payment terms template {0}.", (name,))
			)
	return plan


def booked_doctypes(installed: Iterable[str], hooked: Iterable[str]) -> tuple[list[str], list[str]]:
	"""The booked vouchers on the site, each once: those of ERPNext and HRMS that exist and those other apps name in the
	hook, which must be submittable; installed are the submittable DocTypes of the site. The second list holds what the
	hook names that is no submittable DocType of the site."""
	present = set(installed)
	found, refused = [], []
	for name in (*BOOKED, *hooked):
		if name in present:
			if name not in found:
				found.append(name)
		elif name in hooked and name not in refused:
			refused.append(name)
	return found, refused


def _refused(refused: Sequence[str]) -> list[Change]:
	return [
		Change(
			"note",
			(name,),
			"{0} is left out: an app names it as a booked voucher, but it is no submittable DocType.",
			(Term(name),),
		)
		for name in refused
	]


def plan_protection(doctypes: Sequence[str], protected: Iterable[str], refused: Sequence[str] = ()) -> Plan:
	plan = Plan("protect_attachments", changes=_refused(refused))
	done = set(protected)
	for doctype in doctypes:
		if doctype not in done:
			plan.changes.append(
				Change("protect", (doctype,), "Protect the attachments of submitted {0}.", (Term(doctype),))
			)
	return plan


CUSTOM_RULES = "Frappe keeps the rights of these DocTypes as custom rules of the site from then on; later changes of their standard rights by the app that ships them no longer reach the site."
UNASSIGNED = "Nobody can delete vouchers until the role {0} is assigned to a user."


def plan_delete_rights(
	rights: Mapping[str, Mapping[str, bool]], refused: Sequence[str] = (), role_assigned: bool = False
) -> Plan:
	"""rights maps each booked voucher to the roles with a rule on level 0 and whether that rule allows deleting; the
	role of the item gets select and delete, select being the least Frappe lets a rule hold. Deleting a voucher also
	needs the right to read it (erp_germany.baseline.guard_delete), so the role deletes only what its user may read
	through other roles."""
	plan = Plan("delete_rights", changes=_refused(refused))
	for doctype, roles in rights.items():
		for role, deletes in sorted(roles.items()):
			if deletes and role != ROLE:
				plan.changes.append(
					Change(
						"revoke",
						(doctype, role),
						"{0}: {1} may no longer delete.",
						(Term(doctype), Term(role)),
					)
				)
		if not roles.get(ROLE):
			plan.changes.append(
				Change(
					"grant",
					(doctype, ROLE),
					"{0}: {1} may delete vouchers it can read.",
					(Term(doctype), Term(ROLE)),
				)
			)
	if any(change.action in ("revoke", "grant") for change in plan.changes):
		plan.changes.append(Change("note", (), CUSTOM_RULES))
		if not role_assigned:
			plan.changes.append(Change("note", (ROLE,), UNASSIGNED, (Term(ROLE),)))
	return plan


def enabled_keys(rows: Sequence[Mapping]) -> list[str]:
	"""The items switched on in the rows of the settings, in the order of ITEMS; an item without a row is on."""
	switched = {row.get("item"): bool(row.get("enabled")) for row in rows}
	return [key for key in KEYS if switched.get(key, True)]


def rows_for(rows: Sequence[Mapping]) -> list[dict]:
	"""The rows of the settings, one per item in the order of ITEMS, keeping each switch."""
	switched = {row.get("item"): row.get("enabled") for row in rows}
	return [
		{"item": item.key, "title": item.title, "enabled": 1 if switched.get(item.key, 1) else 0}
		for item in ITEMS
	]


PRIVATE_ROLES = ("Accounts Manager", "System Manager")
NOBODY_PRIVATE = (
	"No role may read level 1 of Company, where shareholders, establishments and tax registrations lie."
)


DERIVED_NOTE = "{0}: {1}, {2}, from {3}: the first day was derived; confirm it on the company by unticking First Day Derived."


def describe_row(table: str, row: Mapping) -> str:
	"""A row by its content, without the name of a person: what it is and nothing that identifies who."""
	match table:
		case "officers":
			return Term(row.get("role") or "")
		case "shareholders":
			return Term(row.get("kind") or "")
		case "establishments":
			return row.get("municipality_key") or ""
		case "tax_registrations":
			return Term(row.get("kind") or "")
	return Term("Tax Regime")


def plan_derived_first_days(rows: Iterable[tuple[str, str, Mapping]]) -> Plan:
	"""rows are (company, table, row) of every row whose first day an app derived; each becomes a note, in that order."""
	plan = Plan("derived_first_days")
	for company, table, row in rows:
		first_day = row.get(fields.FIRST_DAY[table])
		plan.changes.append(
			Change(
				"note",
				(company, table),
				DERIVED_NOTE,
				(company, fields.TABLES[table][1], describe_row(table, row), first_day),
			)
		)
	return plan


def plan_private_rights(holders: Iterable[str]) -> Plan:
	"""holders are the roles that may read level 1 of Company; where there are none, the item grants it again."""
	plan = Plan("private_rights")
	if not list(holders):
		plan.changes.append(Change("note", (), NOBODY_PRIVATE))
		plan.changes.append(
			Change(
				"private",
				PRIVATE_ROLES,
				"Accounts Manager and System Manager get read and write on level 1 of Company.",
			)
		)
	return plan
