"""What installing, migrating and removing the app does beyond its DocTypes and fixtures: the fields of the legal and
tax identity on Company, with the register fields only where erpnext_germany does not bring them, the rights on the
private part of the identity, and the removal of what has no module when the app goes. Frappe removes the module with
its workspace and sidebar, but deletes the sidebar without its on_trash, which would drop the rows of the rail that
lead to it; the dock and the two blocks have no module at all. The Custom Fields and Property Setters carry the module
ERP-Germany, so Frappe removes them with it."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.permissions import add_permission, update_permission_property

from erp_germany import about, legal_block, numbering_rules, overview
from erp_germany import identity_fields as fields

SIDEBAR = "ERP-Germany"
ERPNEXT_GERMANY = "erpnext_germany"


def has_erpnext_germany() -> bool:
	return ERPNEXT_GERMANY in frappe.get_installed_apps()


def company_fields() -> list[dict]:
	company = fields.identity_fields(not has_erpnext_germany())
	return company + numbering_rules.company_fields(company[-1]["fieldname"], fields.MODULE)


def sync_custom_fields():
	"""Create or update the fields on Company; idempotent."""
	create_custom_fields({fields.COMPANY: company_fields()}, ignore_validate=True)
	sync_register_types()


def ensure_identity_schema() -> None:
	"""For a patch of another app that writes the identity in the same bench migrate in which this app's fields on
	Company would only come in after_migrate: create them now, as after_migrate does. Idempotent. It needs the child
	DocTypes of this app, which Frappe creates in the model sync, so it belongs in a post_model_sync patch; called
	before the model sync, it refuses with a message instead of creating fields that point nowhere."""
	missing = [
		doctype for doctype, _label in fields.TABLES.values() if not frappe.db.exists("DocType", doctype)
	]
	if missing:
		frappe.throw(
			frappe._(
				"The DocTypes {0} of ERP-Germany do not exist yet; call ensure_identity_schema in a post_model_sync patch."
			).format(", ".join(missing))
		)
	sync_custom_fields()
	frappe.clear_cache(doctype=fields.COMPANY)


def sync_register_types():
	"""erpnext_germany's register types lack the Gesellschaftsregister of the eingetragene GbR; a Property Setter of
	this app adds it to that field's options."""
	if not has_erpnext_germany():
		return
	options = (frappe.get_meta(fields.COMPANY).get_field("register_type").options or "").split("\n")
	if fields.SOCIETY_REGISTER in options:
		return
	setter = frappe.get_doc(
		{
			"doctype": "Property Setter",
			"doctype_or_field": "DocField",
			"doc_type": fields.COMPANY,
			"field_name": "register_type",
			"property": "options",
			"property_type": "Text",
			"value": "\n".join([*options, fields.SOCIETY_REGISTER]),
			"module": fields.MODULE,
		}
	)
	setter.flags.ignore_validate = True
	setter.insert(ignore_permissions=True)


def grant_private_rights():
	"""Read and write on permission level 1 of Company for the roles that see personal and tax data, once on install;
	an administrator may change them afterwards, and migrations leave them as they are. Frappe keeps permissions it
	was asked to change as custom rules of the DocType from then on (Custom DocPerm)."""
	for role in fields.PRIVATE_ROLES:
		if not frappe.db.exists("Role", role):
			continue
		rule = {"parent": fields.COMPANY, "role": role, "permlevel": fields.PRIVATE_LEVEL, "if_owner": 0}
		if not frappe.db.exists("Custom DocPerm", rule):
			add_permission(fields.COMPANY, role, fields.PRIVATE_LEVEL)
		for right in ("read", "write"):
			update_permission_property(fields.COMPANY, role, fields.PRIVATE_LEVEL, right, 1)


def after_install():
	sync_custom_fields()
	grant_private_rights()


def after_migrate():
	sync_custom_fields()


def after_app_install(app_name: str):
	"""erpnext_germany takes over the register fields of the same names with its own definition; they are its fields
	from then on and must not go when this app is removed. Its register court is a list of courts, so a court entered as
	text becomes the matching entry, and one without a match is cleared with a comment on the Company, so that the
	Company can still be saved."""
	if app_name != ERPNEXT_GERMANY:
		return
	for fieldname in fields.REGISTER_FIELDS:
		frappe.db.set_value(
			"Custom Field",
			{"dt": fields.COMPANY, "fieldname": fieldname},
			"module",
			None,
			update_modified=False,
		)
	frappe.clear_cache(doctype=fields.COMPANY)
	mapped = map_register_courts()
	if mapped["unmatched"]:
		frappe.msgprint(
			frappe._(
				"The register court of {0} matched no entry of erpnext_germany's list and was cleared."
			).format(", ".join(mapped["unmatched"]))
		)
	sync_register_types()


def map_register_courts() -> dict[str, list[str]]:
	"""Puts each Company's register court onto the list of courts of the field; returns the companies changed and the
	ones whose court matched no entry."""
	courts = (frappe.get_meta(fields.COMPANY).get_field("register_court").options or "").split("\n")
	result: dict[str, list[str]] = {"matched": [], "unmatched": []}
	for company, court in frappe.get_all(
		fields.COMPANY,
		filters={"register_court": ["is", "set"]},
		fields=["name", "register_court"],
		as_list=True,
	):
		if court in courts:
			continue
		match = legal_block.match_court(court, courts)
		frappe.db.set_value(fields.COMPANY, company, "register_court", match or "", update_modified=False)
		if match:
			result["matched"].append(company)
			continue
		result["unmatched"].append(company)
		frappe.get_doc(fields.COMPANY, company).add_comment(
			"Comment",
			frappe._(
				"The register court {0} matches no entry of the list of register courts and was cleared; please choose it again."
			).format(court),
		)
	return result


def after_app_uninstall(app_name: str):
	"""Removing erpnext_germany deletes its register fields but keeps their columns; the fields come back with the same
	names, so the values stay readable."""
	if app_name == ERPNEXT_GERMANY:
		sync_custom_fields()
		# bench uninstall-app commits before the hooks of the removal and not after them.
		frappe.db.commit()


def after_uninstall():
	from frappe.desk.doctype.dock.dock import remove_sidebar_rows

	remove_sidebar_rows(SIDEBAR)
	for dock in frappe.get_all("Dock", filters={"app": "erp_germany"}, pluck="name"):
		frappe.delete_doc("Dock", dock, ignore_permissions=True, force=True)
	for block in (overview.BLOCK, about.BLOCK):
		if frappe.db.exists("Custom HTML Block", block):
			frappe.delete_doc("Custom HTML Block", block, ignore_permissions=True, force=True)
	frappe.db.commit()
