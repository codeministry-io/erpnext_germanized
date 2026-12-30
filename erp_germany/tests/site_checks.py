"""What the desk shows of the app erp_germany on a site, checked on the site itself: the workspace ERP-Germany with its
two blocks, the sidebar, the entry on the rail of ERPNext, the icons, the version of the image and the links, in English
and German, and that every user of the desk may open the page and nobody can change anything through it.

The site test of the image runs it after installing every app and again after two migrations:
`bench --site <site> execute erp_germany.tests.site_checks.run --kwargs '{"version": "16.61.0-29"}'`, with the version
the label of the image names. It returns what it found and fails with an AssertionError."""

import json
import re
from pathlib import Path

import frappe

from erp_germany import __version__, about, about_block, overview, overview_block

WORKSPACE = "ERP-Germany"
SIDEBAR = "ERP-Germany"
MODULE = "ERP-Germany"
READER = "erp-germany-reader@example.com"
READER_ROLE = "ERP-Germany Reader"
SIDEBAR_LINKS = [
	("Workspace", WORKSPACE),
	("DocType", "Document Numbering Settings"),
	("DocType", "German Baseline"),
]
BLOCKS = {overview.BLOCK: overview_block.render, about.BLOCK: about_block.render}
SYMBOL_ID = re.compile(r"<symbol\b[^>]*?\sid=\"([^\"]+)\"")


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def run(version: str) -> dict:
	return {
		"workspace": check_workspace(),
		"sidebar": check_sidebar(),
		"rail": check_rail(),
		"icons": check_icons(),
		"page": check_page(version),
		"german": check_german(),
		"reader": check_reader(version),
	}


def check_workspace() -> list[str]:
	from frappe.desk.desktop import get_desktop_page

	workspace = frappe.get_doc("Workspace", WORKSPACE)
	expect(
		(workspace.module, workspace.public, workspace.standard) == (MODULE, 1, 1),
		f"the workspace has the module, public and standard {workspace.module, workspace.public, workspace.standard}",
	)
	expect([row.role for row in workspace.roles] == [], "the workspace is limited to roles")
	blocks = [block["data"].get("custom_block_name") for block in json.loads(workspace.content)]
	expect(blocks == [overview.BLOCK, None, about.BLOCK], f"the workspace shows the blocks {blocks}")
	for name in BLOCKS:
		expect(
			frappe.db.count("Custom HTML Block", {"name": name}) == 1, f"the site has no single block {name}"
		)
		block = frappe.get_doc("Custom HTML Block", name)
		expect((block.private, block.roles) == (0, []), f"the block {name} is private or limited to roles")
	page = get_desktop_page(json.dumps({"name": WORKSPACE, "title": WORKSPACE, "public": 1}))
	labels = [block.label for block in page["custom_blocks"]["items"]]
	expect(labels == list(BLOCKS), f"the desk gets the blocks {labels}")
	return labels


def check_sidebar() -> list[str]:
	from frappe.desk.doctype.sidebar.sidebar import resolve_sidebar

	sidebar = frappe.get_doc("Sidebar", SIDEBAR)
	expect(
		(sidebar.module, sidebar.app, sidebar.standard) == (MODULE, "erp_germany", 1),
		f"the sidebar has the module, app and standard {sidebar.module, sidebar.app, sidebar.standard}",
	)
	resolved = resolve_sidebar(SIDEBAR, frappe.session.user)
	expect(resolved.header_icon == "erp-germany", f"the sidebar shows the icon {resolved.header_icon}")
	links = [(item["link_type"], item["link_to"]) for item in resolved.items]
	expect(links == SIDEBAR_LINKS, f"the sidebar links {links}")
	return [f"{link_type} {link_to}" for link_type, link_to in links]


def check_rail() -> list[str]:
	from frappe.desk.doctype.dock.dock import resolve_app_dock

	expect(frappe.db.count("Dock", {"app": "erp_germany"}) == 1, "the app has no single dock")
	rail = [(item.get("link_type"), item.get("link_to")) for item in resolve_app_dock("erpnext")]
	expect(("Sidebar", SIDEBAR) in rail, f"the rail of ERPNext has no entry for the sidebar: {rail}")
	return [f"{link_type} {link_to}" for link_type, link_to in rail if link_to == SIDEBAR]


def desk_symbols() -> set[str]:
	"""The ids of the symbols of every sprite that the hooks of the installed apps load into the desk. Not every
	sprite is well-formed XML, so the ids are read the way the browser finds them, from the symbol tags."""
	symbols = set()
	for app in frappe.get_installed_apps():
		for url in frappe.get_hooks("app_include_icons", app_name=app):
			owner, _, path = url.removeprefix("/assets/").partition("/")
			sprite = Path(frappe.get_app_path(owner, "public", path)).read_text(encoding="utf-8")
			symbols |= set(SYMBOL_ID.findall(sprite))
	return symbols


def check_icons() -> list[str]:
	"""Each icon of the menu is a symbol the desk has (frappe.utils.icon draws icon-<name>)."""
	sidebar = frappe.get_doc("Sidebar", SIDEBAR)
	dock = frappe.get_doc("Dock", "erp_germany")
	icons = [sidebar.header_icon, frappe.db.get_value("Workspace", WORKSPACE, "icon")]
	icons += [item.icon for item in sidebar.items] + [item.icon for item in dock.items]
	symbols = desk_symbols()
	missing = [icon for icon in icons if f"icon-{icon}" not in symbols]
	expect(missing == [], f"the desk has no symbol for the icons {missing}")
	return icons


def check_page(version: str) -> dict:
	"""Both blocks in English: the version of the image, the apps, the workspaces of the messengers and the links."""
	frappe.local.lang = "en"
	page = overview_block.render()
	expect(f"<strong>{version}</strong>" in page, f"the overview does not show the version {version}")
	expect(
		f'ERP-Germany <span class="text-muted">{__version__}</span>' in page,
		"the overview lists no ERP-Germany",
	)
	installed = frappe.get_installed_apps()
	messengers = [shortcut for shortcut in overview.WORKSPACES if shortcut.app in installed]
	for shortcut in messengers:
		expect(
			frappe.db.exists("Workspace", shortcut.workspace),
			f"the site has no workspace {shortcut.workspace}",
		)
		expect(f'href="{shortcut.route}"' in page, f"the overview does not lead to {shortcut.workspace}")
	block = about_block.render()
	expect(f"ERP-Germany {version}</div>" in block, f"the block about ERP-Germany does not show {version}")
	for _label, url in (*about.LINKS, ("encircle360.com", about.SERVICES)):
		expect(
			f'href="{url}" target="_blank" rel="noopener noreferrer"' in block,
			f"the block does not link {url}",
		)
	for render in BLOCKS.values():
		methods = frappe.allowed_http_methods_for_whitelisted_func.get(render)
		# Frappe adds QUERY, a read-only method with the semantics of GET, to every endpoint that allows GET.
		expect(
			tuple(methods or ()) == ("GET", "QUERY"),
			f"{render.__module__} answers {methods}, not only GET and the QUERY that Frappe adds to it",
		)
	return {"version": version, "workspaces": [shortcut.workspace for shortcut in messengers]}


def check_german() -> list[str]:
	frappe.local.lang = "de"
	try:
		texts = [
			"Digitale Souveränität für deutsche Unternehmen.",
			"Diese Installation läuft mit ERP-Germany, der Distribution von ERPNext für deutsche Unternehmen.",
			"Version der Distribution:",
			"Apps auf dieser Site",
		]
		page = overview_block.render()
		for text in texts:
			expect(text in page, f"the overview does not say in German: {text}")
		block = about_block.render()
		for text in (
			"ERP-Germany ist freie Software (Apache-2.0) der encircle360 GmbH",
			"Quelltext",
			"Fehler melden",
		):
			expect(text in block, f"the block about ERP-Germany does not say in German: {text}")
	finally:
		frappe.local.lang = "en"
	return texts


def make_reader() -> str:
	"""A user of the desk with a role that grants nothing but the desk."""
	if not frappe.db.exists("Role", READER_ROLE):
		frappe.get_doc({"doctype": "Role", "role_name": READER_ROLE, "desk_access": 1}).insert(
			ignore_permissions=True
		)
	if not frappe.db.exists("User", READER):
		user = frappe.get_doc(
			{"doctype": "User", "email": READER, "first_name": "Reader", "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		user.add_roles(READER_ROLE)
	# The user has to outlive the rollbacks after the changes it tries.
	frappe.db.commit()
	return READER


def refused(change) -> bool:
	"""Whether the desk refuses a change; a change that goes through is rolled back."""
	try:
		change()
	except frappe.PermissionError, frappe.ValidationError:
		return True
	finally:
		frappe.db.rollback()
	return False


def check_reader(version: str) -> dict:
	from frappe.desk.desktop import Workspace, get_desktop_page

	reader = make_reader()
	expect(
		frappe.db.get_value("User", reader, "user_type") == "System User", f"{reader} is no user of the desk"
	)
	frappe.set_user(reader)
	try:
		expect(
			Workspace({"name": WORKSPACE}, minimal=True).is_permitted(),
			f"{reader} may not open the workspace",
		)
		page = get_desktop_page(json.dumps({"name": WORKSPACE, "title": WORKSPACE, "public": 1}))
		labels = [block.label for block in page["custom_blocks"]["items"]]
		expect(labels == list(BLOCKS), f"{reader} gets the blocks {labels}")
		for name, render in BLOCKS.items():
			expect(frappe.has_permission("Custom HTML Block", "read", name), f"{reader} may not read {name}")
			expect(
				not frappe.has_permission("Custom HTML Block", "write", name), f"{reader} may change {name}"
			)
			expect(version in render(), f"{reader} does not see the version in {name}")

		def change_block():
			block = frappe.get_doc("Custom HTML Block", about.BLOCK)
			block.html = "<p>changed</p>"
			block.save()

		def change_workspace():
			workspace = frappe.get_doc("Workspace", WORKSPACE)
			workspace.content = "[]"
			workspace.save()

		expect(refused(change_block), f"{reader} could change the block {about.BLOCK}")
		expect(refused(change_workspace), f"{reader} could change the workspace {WORKSPACE}")
	finally:
		frappe.set_user("Administrator")
	return {"user": reader, "blocks": labels, "changes": "refused"}
