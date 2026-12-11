"""What removing the app does: Frappe removes the module with its workspace and sidebar, but deletes the sidebar
without its on_trash, which would drop the rows of the rail that lead to it; the dock and the two blocks have no
module at all."""

import frappe

from erp_germany import about, overview

SIDEBAR = "ERP-Germany"


def after_uninstall():
	from frappe.desk.doctype.dock.dock import remove_sidebar_rows

	remove_sidebar_rows(SIDEBAR)
	for dock in frappe.get_all("Dock", filters={"app": "erp_germany"}, pluck="name"):
		frappe.delete_doc("Dock", dock, ignore_permissions=True, force=True)
	for block in (overview.BLOCK, about.BLOCK):
		if frappe.db.exists("Custom HTML Block", block):
			frappe.delete_doc("Custom HTML Block", block, ignore_permissions=True, force=True)
