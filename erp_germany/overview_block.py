"""The block Übersicht ERP-Germany for the desk, in the language of the user (the pure part is overview.py): the
version of the image, the apps of the site with their versions and the workspaces of the messengers the user may
open."""

import frappe
from frappe import _
from frappe.desk.desktop import Workspace

from erp_germany import image, overview


@frappe.whitelist(methods=["GET"])
def render() -> str:
	return overview.render(
		_, image.version(), installed_apps(), overview.shortcuts(frappe.get_installed_apps(), permitted)
	)


def installed_apps() -> list[overview.InstalledApp]:
	"""The apps of the site in the order they were installed, each with the title of its hooks and its version."""
	return [
		overview.InstalledApp(
			(frappe.get_hooks("app_title", app_name=app) or [app])[0],
			str(getattr(frappe.get_module(app), "__version__", "")),
		)
		for app in frappe.get_installed_apps()
	]


def permitted(workspace: str) -> bool:
	"""Whether the workspace is on the site and the user may open it, as the desk decides it for its sidebar."""
	return bool(
		frappe.db.exists("Workspace", workspace)
		and Workspace({"name": workspace}, minimal=True).is_permitted()
	)
