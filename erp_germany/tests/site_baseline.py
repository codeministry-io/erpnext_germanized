"""The German baseline, checked on a site at the end of the site test, because it changes rights and settings the other
checks rely on: nothing of it is applied on install, the preview names what would change and the day the fiscal years
are counted from, applying changes only the items switched on, the role for deleting adds only that right, and a second
preview and a second run find nothing left to do."""

import frappe

from erp_germany import baseline
from erp_germany import baseline_items as items
from erp_germany.tests.site_identity import COMPANY, PARTNERSHIP
from erp_germany.tests.site_numbering import draft_journal_entry

AS_OF = "2026-07-01"
CLERK = "erp-germany-clerk@example.com"
DELETER = "erp-germany-deleter@example.com"


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def reports(found: dict) -> dict[str, dict]:
	return {report["item"]: report for report in found["items"]}


def check_untouched() -> dict:
	result = baseline.preview(AS_OF)
	expect(result["as_of"] == AS_OF, f"the preview counted the fiscal years from {result['as_of']}")
	before = reports(result)
	expect(list(before) == list(items.KEYS), f"the preview lists {list(before)}")
	expect(before["rounding"]["changes"], "commercial rounding is set before anyone applied it")
	expect(before["payment_terms"]["changes"], "the payment terms exist before anyone applied them")
	expect(before["delete_rights"]["changes"], "the delete rights are hardened before anyone applied them")
	notes = before["delete_rights"]["changes"]
	expect(
		any("Nobody can delete" in text for text in notes),
		f"the preview does not say the role is unassigned: {notes}",
	)
	expect(
		any("custom rules" in text for text in notes), f"the preview does not name the custom rules: {notes}"
	)
	expect(
		frappe.db.get_single_value("System Settings", "rounding_method") != "Commercial Rounding",
		"the install set commercial rounding",
	)
	try:
		baseline.apply(None)
	except frappe.ValidationError:
		pass
	else:
		raise AssertionError("applying without the day of a preview went through")
	return {key: len(report["changes"]) for key, report in before.items()}


def user(email: str, roles: list[str]) -> str:
	if not frappe.db.exists("User", email):
		doc = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		)
		doc.insert(ignore_permissions=True)
		doc.add_roles(*roles)
	return email


def check_apply() -> dict:
	settings = frappe.get_doc(baseline.SETTINGS)
	settings.set("items", items.rows_for([{"item": "unit_codes", "enabled": 0}]))
	settings.save(ignore_permissions=True)
	applied = reports(baseline.apply(AS_OF))
	expect("unit_codes" not in applied, "a switched-off item was applied")
	expect(
		frappe.db.get_single_value("System Settings", "rounding_method") == "Commercial Rounding", "rounding"
	)
	expect(
		frappe.db.get_single_value("Accounts Settings", "enable_immutable_ledger") == 1, "immutable ledger"
	)
	for year in (2026, 2027):
		covered = frappe.db.exists(
			"Fiscal Year",
			{"year_start_date": ["<=", f"{year}-01-01"], "year_end_date": [">=", f"{year}-12-31"]},
		)
		expect(covered, f"no fiscal year covers {year}")
	for name, days, _text in items.PAYMENT_TERMS:
		expect(frappe.db.get_value("Payment Term", name, "credit_days") == days, f"the payment term {name}")
		expect(frappe.db.exists("Payment Terms Template", name), f"the payment terms template {name}")
	expect(
		frappe.get_meta("Sales Invoice").protect_attached_files,
		"attachments of sales invoices are not protected",
	)
	rules = frappe.get_all(
		"Custom DocPerm", filters={"parent": "Journal Entry", "permlevel": 0}, fields=["*"]
	)
	deleters = [rule.role for rule in rules if rule.get("delete")]
	expect(deleters == [items.ROLE], f"the roles that may delete journal entries are {deleters}")
	(own,) = [rule for rule in rules if rule.role == items.ROLE]
	expect(
		(own.select, own.read, own.write) == (1, 0, 0), f"the role {items.ROLE} holds more than select: {own}"
	)
	frappe.db.commit()
	clerk = user(CLERK, ["Accounts User"])
	deleter = user(DELETER, ["Accounts User", items.ROLE])
	alone = user("erp-germany-alone@example.com", [items.ROLE])
	frappe.db.commit()
	frappe.clear_cache()
	expect(not frappe.has_permission("Journal Entry", "delete", user=clerk), f"{clerk} may still delete")
	expect(frappe.has_permission("Journal Entry", "delete", user=deleter), f"{deleter} may not delete")
	expect(frappe.has_permission("Journal Entry", "read", user=deleter), f"{deleter} may not read")
	expect(
		not frappe.has_permission("Journal Entry", "read", user=alone), f"the role alone lets {alone} read"
	)
	deletions = check_deleting(deleter, alone)
	return {key: len(report["changes"]) for key, report in applied.items()} | {"deleting": deletions}


def deleted_by(person: str, name: str, ignore_permissions: bool = False) -> bool:
	"""Whether the journal entry can be deleted during the user's request, by the user or by server code that ignores
	permissions; a refusal leaves it in place."""
	frappe.set_user(person)
	try:
		frappe.delete_doc("Journal Entry", name, ignore_permissions=ignore_permissions)
	except frappe.PermissionError:
		return False
	finally:
		frappe.set_user("Administrator")
		frappe.clear_messages()
	return True


def check_deleting(deleter: str, alone: str) -> dict:
	"""Deleting a draft needs the right to read it: the role alone cannot, with Accounts User it can, and User
	Permissions per company count; server code that deletes with ignore_permissions=True during the request of a user
	who cannot read the draft can."""
	limited = user("erp-germany-limited@example.com", ["Accounts User", items.ROLE])
	if not frappe.db.exists(
		"User Permission", {"user": limited, "allow": "Company", "for_value": PARTNERSHIP}
	):
		frappe.get_doc(
			{"doctype": "User Permission", "user": limited, "allow": "Company", "for_value": PARTNERSHIP}
		).insert(ignore_permissions=True)
	drafts = {
		key: draft_journal_entry(company)
		for key, company in (
			("alone", COMPANY),
			("deleter", COMPANY),
			("other company", COMPANY),
			("own company", PARTNERSHIP),
			("server code", COMPANY),
		)
	}
	frappe.db.commit()
	found = {
		"alone": deleted_by(alone, drafts["alone"]),
		"deleter": deleted_by(deleter, drafts["deleter"]),
		"other company": deleted_by(limited, drafts["other company"]),
		"own company": deleted_by(limited, drafts["own company"]),
		"server code": deleted_by(limited, drafts["server code"], ignore_permissions=True),
	}
	expect(
		found
		== {
			"alone": False,
			"deleter": True,
			"other company": False,
			"own company": True,
			"server code": True,
		},
		f"who could delete which draft: {found}",
	)
	expect(frappe.db.exists("Journal Entry", drafts["alone"]), "the refused draft is gone")
	frappe.db.commit()
	return found


def check_again() -> dict:
	after = reports(baseline.preview(AS_OF))
	left = {
		key: [text for text in report["changes"] if "custom rules" not in text]
		for key, report in after.items()
		if report["enabled"] and report["available"] and report["changes"]
	}
	left = {key: changes for key, changes in left.items() if changes}
	expect(left == {}, f"after applying, the preview still names {left}")
	again = reports(baseline.apply(AS_OF))
	expect(all(not report["changes"] for report in again.values()), f"a second run changed {again}")
	return {"unit_codes_available": after["unit_codes"]["available"]}


def check_roles() -> dict:
	"""System Manager opens and applies the page; Accounts Manager opens it and its preview but may not apply; any other
	role cannot open the settings and reaches the page german-baseline, which names the roles."""
	from frappe.desk.desk_page import get as get_page

	manager = user("erp-germany-baseline-manager@example.com", ["Accounts Manager"])
	clerk = user("erp-germany-baseline-clerk@example.com", ["Accounts User"])
	found = {}
	frappe.set_user(manager)
	try:
		found["manager reads"] = bool(frappe.has_permission("German Baseline", "read"))
		found["manager writes"] = bool(frappe.has_permission("German Baseline", "write"))
		found["manager previews"] = bool(baseline.preview(AS_OF)["items"])
		try:
			baseline.apply(AS_OF)
		except frappe.PermissionError as error:
			found["manager applies"] = str(error)
	finally:
		frappe.set_user("Administrator")
		frappe.clear_messages()
	frappe.set_user(clerk)
	try:
		found["clerk reads"] = bool(frappe.has_permission("German Baseline", "read", print_logs=False))
		try:
			baseline.preview(AS_OF)
		except frappe.PermissionError as error:
			found["clerk previews"] = str(error)
		found["clerk reaches the page"] = get_page("german-baseline").get("title")
	finally:
		frappe.set_user("Administrator")
		frappe.clear_messages()
	expect(found["manager reads"] and not found["manager writes"] and found["manager previews"], f"{found}")
	expect("System Manager" in found.get("manager applies", ""), f"applying as Accounts Manager: {found}")
	expect(not found["clerk reads"] and "Accounts Manager" in found.get("clerk previews", ""), f"{found}")
	expect(found["clerk reaches the page"] == "German Baseline", f"the page for other roles: {found}")
	return found


def run() -> dict:
	frappe.local.lang = "en"
	return {
		"roles": check_roles(),
		"untouched": check_untouched(),
		"applied": check_apply(),
		"again": check_again(),
	}
