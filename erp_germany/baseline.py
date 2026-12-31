"""The German baseline on the site: what each item of erp_germany.baseline_items would change, and applying the items
switched on in the German Baseline settings when a System Manager asks for it. Installing or migrating the app applies
nothing. The preview fixes the day the fiscal years are counted from, and applying takes that day back, so that it
creates what the preview showed."""

import datetime

import frappe
from frappe import _
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.permissions import add_permission, setup_custom_perms, update_permission_property
from frappe.utils import getdate

from erp_germany import baseline_items as items
from erp_germany import display, identity_fields

SETTINGS = "German Baseline"
HOOK = "erp_germany_booked_documents"


def _booked() -> tuple[list[str], list[str]]:
	submittable = set(
		frappe.get_all("DocType", filters={"istable": 0, "issingle": 0, "is_submittable": 1}, pluck="name")
	)
	return items.booked_doctypes(submittable, frappe.get_hooks(HOOK))


def _settings_values(key: str) -> dict:
	current = {}
	for doctype, fieldname, _target in items.SETTINGS[key]:
		if frappe.get_meta(doctype).has_field(fieldname):
			current[(doctype, fieldname)] = frappe.db.get_single_value(doctype, fieldname)
	return current


def _unit_code_list() -> str | None:
	"""The first code list of units on the site, in the order eu_einvoice reads them."""
	from erpnext.edi.doctype.code_list.code_list import resolve_code_list

	return next(filter(None, (resolve_code_list(uri) for uri in items.UNIT_CODE_LISTS)), None)


def _unit_codes() -> items.Plan:
	code_list = _unit_code_list()
	if not code_list:
		return items.plan_unit_codes(False, [], {}, [])
	codes = {
		row.common_code: row.name
		for row in frappe.get_all(
			"Common Code",
			filters={"code_list": code_list, "common_code": ["in", list(items.UNIT_CODES.values())]},
			fields=["name", "common_code"],
		)
	}
	links = frappe.get_all(
		"Dynamic Link",
		filters={
			"parenttype": "Common Code",
			"link_doctype": "UOM",
			"link_name": ["in", list(items.UNIT_CODES)],
		},
		fields=["parent", "link_name"],
	)
	in_list = set(
		frappe.get_all(
			"Common Code",
			filters={"name": ["in", [link.parent for link in links] or [""]], "code_list": code_list},
			pluck="name",
		)
	)
	linked = [link.link_name for link in links if link.parent in in_list]
	units = frappe.get_all("UOM", filters={"name": ["in", list(items.UNIT_CODES)]}, pluck="name")
	return items.plan_unit_codes(True, units, codes, linked)


def _rights(doctypes: list[str]) -> dict[str, dict[str, bool]]:
	rights = {}
	for doctype in doctypes:
		table = "Custom DocPerm" if frappe.db.exists("Custom DocPerm", {"parent": doctype}) else "DocPerm"
		rules = frappe.get_all(
			table, filters={"parent": doctype, "permlevel": 0, "if_owner": 0}, fields=["*"]
		)
		roles: dict[str, bool] = {}
		for rule in rules:
			roles[rule.role] = roles.get(rule.role, False) or bool(rule.get("delete"))
		rights[doctype] = roles
	return rights


def _day(value) -> datetime.date:
	if isinstance(value, datetime.date):
		return value
	try:
		return datetime.date.fromisoformat(str(value or "").strip()[:10])
	except ValueError:
		frappe.throw(
			_("Show the preview first; applying takes the day the preview counted the fiscal years from.")
		)


def plans(as_of: datetime.date) -> list[items.Plan]:
	"""The plan of every item, whether switched on or not, with the fiscal years counted from as_of."""
	booked, refused = _booked()
	protected = [doctype for doctype in booked if frappe.get_meta(doctype).protect_attached_files]
	years = frappe.get_all("Fiscal Year", fields=["name", "year_start_date", "year_end_date"])
	for year in years:
		year.year_start_date, year.year_end_date = getdate(year.year_start_date), getdate(year.year_end_date)
	return [
		items.plan_settings(
			"rounding", _settings_values("rounding"), bool(frappe.db.exists("GL Entry", {"is_cancelled": 0}))
		),
		items.plan_settings("immutable_ledger", _settings_values("immutable_ledger")),
		items.plan_fiscal_years(years, as_of),
		_unit_codes(),
		items.plan_payment_terms(
			frappe.get_all("Payment Term", pluck="name"),
			frappe.get_all("Payment Terms Template", pluck="name"),
		),
		items.plan_protection(booked, protected, refused),
		items.plan_delete_rights(
			_rights(booked),
			refused,
			bool(frappe.db.exists("Has Role", {"role": items.ROLE, "parenttype": "User"})),
		),
		items.plan_private_rights(
			frappe.get_all(
				"Custom DocPerm",
				filters={"parent": "Company", "permlevel": 1, "read": 1},
				pluck="role",
			)
		),
		items.plan_derived_first_days(_derived_first_days()),
	]


def _derived_first_days() -> list[tuple[str, str, dict]]:
	"""Every row of the identity whose first day an app derived, by company and table, in the order of the form."""
	found = []
	for table, (doctype, _label) in identity_fields.TABLES.items():
		rows = frappe.get_all(
			doctype,
			filters={identity_fields.FIRST_DAY_DERIVED: 1, "parenttype": identity_fields.COMPANY},
			fields=["parent", "idx", *_described_fields(doctype), identity_fields.FIRST_DAY[table]],
			order_by="parent, idx",
		)
		found += [(row.parent, table, row) for row in rows]
	return sorted(
		found, key=lambda entry: (entry[0], list(identity_fields.TABLES).index(entry[1]), entry[2].idx)
	)


def _described_fields(doctype: str) -> list[str]:
	meta = frappe.get_meta(doctype)
	return [fieldname for fieldname in ("role", "kind", "municipality_key") if meta.has_field(fieldname)]


def _enabled() -> list[str]:
	return items.enabled_keys([row.as_dict() for row in frappe.get_doc(SETTINGS).items])


def _text(change: items.Change) -> str:
	return display.message(change.message, change.args)


def _report(plan: items.Plan, enabled: list[str]) -> dict:
	item = next(item for item in items.ITEMS if item.key == plan.key)
	return {
		"item": plan.key,
		"title": _(item.title),
		"description": _(item.description),
		"enabled": plan.key in enabled,
		"available": plan.available,
		"reason": _(plan.reason) if plan.reason else "",
		"changes": [_text(change) for change in plan.changes],
	}


def governed_doctypes() -> set[str]:
	return set(_booked()[0])


def guard_delete(doc, method=None) -> None:
	"""doc_events: on_trash of every DocType. Frappe checks the right to delete on its own; for the booked vouchers
	this app governs, deleting also needs the right to read the document, so that nobody deletes what they may not
	see, such as a draft of another company. Server code that deletes with ignore_permissions=True decides itself, as
	Frappe's own check of the right to delete lets it."""
	if doc.flags.ignore_permissions:
		return
	if doc.doctype in governed_doctypes() and not doc.has_permission("read"):
		frappe.throw(
			_("You may not delete {0} {1}: deleting it needs the right to read it.").format(
				_(doc.doctype), doc.name
			),
			frappe.PermissionError,
		)


def _require(roles: tuple[str, ...], message: str) -> None:
	if frappe.session.user != "Administrator" and not set(roles) & set(frappe.get_roles()):
		frappe.throw(_(message), frappe.PermissionError, title=_("Not permitted"))


@frappe.whitelist(methods=["GET"])
def preview(as_of: str | None = None) -> dict:
	"""What each item would change, with the day the fiscal years are counted from (today unless given); nothing is
	written. Open to System Manager and Accounts Manager, who may read the page without applying anything."""
	_require(items.READERS, "The German Baseline is open to the roles System Manager and Accounts Manager.")
	day = _day(as_of) if as_of else datetime.date.fromisoformat(str(getdate()))
	enabled = _enabled()
	return {"as_of": str(day), "items": [_report(plan, enabled) for plan in plans(day)]}


def _apply_change(change: items.Change) -> None:
	match change.action:
		case "set":
			# Saving the whole settings document would also check fields this item does not touch, such as the
			# mandatory System Settings a site gets only from the setup wizard.
			doctype, fieldname, value = change.target
			frappe.db.set_single_value(doctype, fieldname, value)
		case "create":
			name, start, end = change.target
			frappe.get_doc(
				{"doctype": "Fiscal Year", "year": name, "year_start_date": start, "year_end_date": end}
			).insert(ignore_permissions=True)
		case "link":
			common_code, unit = change.target
			code = frappe.get_doc("Common Code", common_code)
			code.append("applies_to", {"link_doctype": "UOM", "link_name": unit})
			code.save(ignore_permissions=True)
		case "term":
			name, days, text = change.target
			frappe.get_doc(
				{
					"doctype": "Payment Term",
					"payment_term_name": name,
					"invoice_portion": 100,
					"due_date_based_on": items.CALENDAR,
					"credit_days": days,
					"description": text,
				}
			).insert(ignore_permissions=True)
		case "template":
			name, days, text = change.target
			frappe.get_doc(
				{
					"doctype": "Payment Terms Template",
					"template_name": name,
					"terms": [
						{
							"payment_term": name,
							"invoice_portion": 100,
							"due_date_based_on": items.CALENDAR,
							"credit_days": days,
							"description": text,
						}
					],
				}
			).insert(ignore_permissions=True)
		case "protect":
			(doctype,) = change.target
			make_property_setter(doctype, None, "protect_attached_files", 1, "Check", for_doctype=True)
		case "private":
			from erp_germany.install import grant_private_rights

			grant_private_rights()
		case "revoke":
			# update_permission_property picks any rule of the role on the level, also one limited to the owner.
			doctype, role = change.target
			setup_custom_perms(doctype)
			for rule in frappe.get_all(
				"Custom DocPerm",
				filters={"parent": doctype, "role": role, "permlevel": 0, "if_owner": 0},
				pluck="name",
			):
				frappe.db.set_value("Custom DocPerm", rule, "delete", 0)
			frappe.clear_cache(doctype=doctype)
		case "grant":
			doctype, role = change.target
			if not frappe.db.exists("Role", role):
				frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
					ignore_permissions=True
				)
			if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0}):
				# Select is the least a rule may hold; reading comes from the user's other roles. A new rule starts
				# with the defaults of Custom DocPerm, which include read and export.
				add_permission(doctype, role, 0, ptype="select")
			update_permission_property(doctype, role, 0, "delete", 1)
			for right in ("read", "export", "print", "email", "report", "share"):
				update_permission_property(doctype, role, 0, right, 0)


@frappe.whitelist(methods=["POST"])
def apply(as_of: str | None = None) -> dict:
	"""Applies the items switched on, in the order of the list, with the day of the preview; returns what changed per
	item."""
	_require(items.APPLIERS, "Only the role System Manager may apply the German Baseline.")
	day = _day(as_of)
	enabled = _enabled()
	done = []
	for plan in plans(day):
		if plan.key not in enabled or not plan.available:
			continue
		for change in plan.changes:
			if change.action != "note":
				_apply_change(change)
		done.append(_report(plan, enabled))
	frappe.clear_cache()
	return {"as_of": str(day), "items": done}
