"""The block Über ERP-Germany for the desk, in the language of the user (the pure part is about.py)."""

import frappe
from frappe import _

from erp_germany import __version__, about, image


@frappe.whitelist(methods=["GET"])
def render() -> str:
	return about.render(_, image.version() or __version__)
