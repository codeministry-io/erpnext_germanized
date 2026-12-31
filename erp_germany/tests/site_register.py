"""The register fields when erpnext_germany goes and comes back, checked on a site in two steps around bench
uninstall-app and install-app of erpnext_germany: without it the fields are this app's, with the court as text, and the
values stay; when it comes back, a court written as text becomes the entry of its list, and one without a match is
cleared with a comment, so that the Company can still be saved."""

import frappe

from erp_germany import identity_fields as fields
from erp_germany.tests.site_identity import COMPANY, PARTNERSHIP, without_chart


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def after_removal() -> dict:
	"""After erpnext_germany is removed: this app's register fields, the values still there, then courts as text."""
	expect("erpnext_germany" not in frappe.get_installed_apps(), "erpnext_germany is still installed")
	register = {
		row.fieldname: row
		for row in frappe.get_all(
			"Custom Field",
			filters={"dt": "Company", "fieldname": ["in", fields.REGISTER_FIELDS]},
			fields=["fieldname", "fieldtype", "module"],
		)
	}
	expect(set(register) == set(fields.REGISTER_FIELDS), f"the register fields after the removal: {register}")
	expect(register["register_court"].fieldtype == "Data", "the register court is no text field")
	expect(all(row.module == fields.MODULE for row in register.values()), "the fields are not this app's")
	court = frappe.db.get_value("Company", COMPANY, "register_court")
	expect(court == "Berlin (Charlottenburg)", f"the court of {COMPANY} after the removal is {court}")

	def set_courts():
		for name, court in (
			(COMPANY, "Amtsgericht Berlin (Charlottenburg)"),
			(PARTNERSHIP, "Amtsgericht Atlantis"),
		):
			company = frappe.get_doc("Company", name)
			company.register_court = court
			company.save(ignore_permissions=True)

	without_chart(set_courts)
	frappe.db.commit()
	return {"fields": sorted(register), "court": court}


def after_return() -> dict:
	"""After erpnext_germany is installed again: its fields, the matching court mapped, the other cleared with a comment,
	and both companies can be saved."""
	court = frappe.db.get_value("Company", COMPANY, "register_court")
	expect(court == "Berlin (Charlottenburg)", f"the court of {COMPANY} was not mapped: {court}")
	cleared = frappe.db.get_value("Company", PARTNERSHIP, "register_court")
	expect(not cleared, f"the court without a match was kept: {cleared}")
	comments = frappe.get_all(
		"Comment",
		filters={
			"reference_doctype": "Company",
			"reference_name": PARTNERSHIP,
			"content": ["like", "%Atlantis%"],
		},
		pluck="name",
	)
	expect(comments, "the cleared court left no comment")
	expect(
		frappe.get_meta("Company").get_field("register_court").fieldtype == "Select",
		"no select of the courts",
	)

	def save_both():
		for name in (COMPANY, PARTNERSHIP):
			frappe.get_doc("Company", name).save(ignore_permissions=True)

	without_chart(save_both)
	frappe.db.commit()
	return {"mapped": court, "cleared": PARTNERSHIP}
