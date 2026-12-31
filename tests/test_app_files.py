"""The app erp_germany as bench installs it, read from the files without a bench: its package, its hooks, the workspace
ERP-Germany with its two blocks, the sidebar, the entry on the rail of ERPNext, the icons and the German texts.

ERPNext shapes the sidebar of a module as links with an icon of their own, the workspace first. An icon is a symbol of
the sprites the desk loads: those of Frappe, of which DESK_SYMBOLS names the ones used here, and the app's own
(app_include_icons in hooks.py). The site test checks the same against the sprites of the image."""

import ast
import json
import re
import tomllib
from xml.etree import ElementTree

from app_markup import APP, ASSETS, ROOT, remote, translations
from erp_germany import __version__, about, hooks, overview

PACKAGE = APP.parent
MODULE = APP / "erp_germany"
WORKSPACE = MODULE / "workspace" / "erp_germany" / "erp_germany.json"
SIDEBAR = MODULE / "sidebar" / "erp_germany" / "erp_germany.json"
DOCK = APP / "dock" / "erp_germany" / "erp_germany.json"
FIXTURE = APP / "fixtures" / "custom_html_block.json"
SVG = "{http://www.w3.org/2000/svg}"
# The symbols of Frappe 16 that the menu uses, from frappe/public/icons/lucide/icons.svg.
DESK_SYMBOLS = {"icon-house", "icon-layers", "icon-hash", "icon-shield-check"}
BLOCKS = {
	overview.BLOCK: "erp_germany.overview_block.render",
	about.BLOCK: "erp_germany.about_block.render",
}


def read_json(path):
	return json.loads(path.read_text(encoding="utf-8"))


def own_symbols() -> dict[str, ElementTree.Element]:
	return {
		symbol.get("id"): symbol
		for url in hooks.app_include_icons
		for symbol in ElementTree.parse(APP / "public" / url.removeprefix(ASSETS))
		.getroot()
		.iter(f"{SVG}symbol")
	}


def symbol(icon: str) -> str:
	"""The symbol the desk draws for an icon (frappe.utils.icon in frappe/public/js/frappe/utils/utils.js)."""
	return icon if icon.startswith("es-") else f"icon-{icon}"


def whitelisted() -> dict[str, set[str]]:
	"""The dotted name of each whitelisted function of the app with the verbs it allows; no ``methods`` allows all."""
	found = {}
	for path in APP.rglob("*.py"):
		module = ".".join(path.relative_to(PACKAGE).with_suffix("").parts)
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if isinstance(node, ast.FunctionDef):
				for decorator in node.decorator_list:
					if "whitelist" in ast.unparse(decorator):
						verbs = {"GET", "POST", "PUT", "DELETE"}
						if isinstance(decorator, ast.Call):
							for keyword in decorator.keywords:
								if keyword.arg == "methods":
									verbs = set(ast.literal_eval(keyword.value))
						found[f"{module}.{node.name}"] = verbs
	return found


class TestPackage:
	def test_names_the_app_its_publisher_and_the_licence_of_the_repository(self):
		project = tomllib.loads((PACKAGE / "pyproject.toml").read_text(encoding="utf-8"))
		assert project["project"]["name"] == "erp_germany"
		assert project["project"]["license"] == "Apache-2.0"
		assert project["project"]["dynamic"] == ["version"]
		assert project["project"]["dependencies"] == []
		assert project["project"]["requires-python"] == ">=3.14"
		assert project["build-system"]["build-backend"] == "setuptools.build_meta"
		assert project["tool"]["setuptools"]["package-dir"] == {"erp_germany": "erp_germany"}
		assert set(project["tool"]) == {"setuptools", "bench"}
		assert project["tool"]["bench"]["frappe-dependencies"] == {
			"frappe": ">=16.0.0,<17.0.0",
			"erpnext": ">=16.0.0,<17.0.0",
		}
		assert (hooks.app_name, hooks.app_title) == ("erp_germany", "ERP-Germany")
		assert (hooks.app_publisher, hooks.app_license) == ("encircle360 GmbH", "Apache-2.0")
		assert hooks.required_apps == ["frappe/erpnext"]
		assert (APP / "modules.txt").read_text(encoding="utf-8") == "ERP-Germany\n"

	def test_the_version_is_one_pip_accepts(self):
		assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.[1-9][0-9]*", __version__)

	def test_the_hooks_of_the_app(self):
		"""The fields of the identity come on install and migrate, follow erpnext_germany's register fields, and a
		Company is checked before saving; the blocks are fixtures. Nothing runs on a schedule, nothing overrides a
		class or a method of another app."""
		names = {name for name in vars(hooks) if not name.startswith("_")}
		assert (
			sorted(
				names
				& {
					"scheduler_events",
					"doctype_list_js",
					"app_include_js",
					"app_include_css",
					"override_doctype_class",
					"override_whitelisted_methods",
					"permission_query_conditions",
					"has_permission",
					"boot_session",
					"website_route_rules",
				}
			)
			== []
		)
		assert hooks.fixtures == [
			{"dt": "Custom HTML Block", "filters": [["name", "in", [overview.BLOCK, about.BLOCK]]]}
		]
		assert hooks.after_install == ["erp_germany.install.after_install"]
		assert hooks.after_migrate == ["erp_germany.install.after_migrate"]
		assert hooks.after_app_install == ["erp_germany.install.after_app_install"]
		assert hooks.after_app_uninstall == ["erp_germany.install.after_app_uninstall"]
		assert hooks.after_uninstall == ["erp_germany.install.after_uninstall"]
		assert hooks.doc_events == {
			"Company": {
				"validate": [
					"erp_germany.identity.validate_company",
					"erp_germany.numbering.validate_company",
				]
			},
			"Customer": {"autoname": "erp_germany.numbering.number_party"},
			"Supplier": {"autoname": "erp_germany.numbering.number_party"},
			"*": {
				"on_trash": ["erp_germany.baseline.guard_delete", "erp_germany.numbering.revert_counter"],
				"after_delete": "erp_germany.numbering.keep_counter",
			},
			"Sales Invoice": {"after_einvoice_generation": "erp_germany.einvoice.write_seller"},
		}
		assert hooks.naming_series_variables == {"DOCPREFIX": "erp_germany.numbering.document_prefix"}
		assert hooks.jinja == {"methods": ["erp_germany.identity.erp_germany_legal_block"]}

	def test_the_endpoints_read_and_only_counters_and_baseline_change_with_a_post(self):
		assert whitelisted() == {
			**{method: {"GET"} for method in BLOCKS.values()},
			"erp_germany.numbering.proposed_document_types": {"GET"},
			"erp_germany.numbering.align_party_counters": {"POST"},
			"erp_germany.baseline.preview": {"GET"},
			"erp_germany.baseline.apply": {"POST"},
		}


class TestPictures:
	def test_the_logo_and_the_picture_are_those_of_the_documentation(self):
		for name in ("erp-germany-logo.svg", "boten-team.svg"):
			assert (APP / "public" / "images" / name).read_bytes() == (
				ROOT / "docs" / "bilder" / name
			).read_bytes()

	def test_the_pictures_load_nothing(self):
		for path in (APP / "public").rglob("*.svg"):
			text = path.read_text(encoding="utf-8")
			assert re.findall(r"""(?:xlink:)?href=["'](?!#)|@import|<script""", text) == [], path.name


class TestIcons:
	def test_the_icon_of_the_app_is_the_logo(self):
		symbols = own_symbols()
		assert list(symbols) == ["icon-erp-germany"]
		logo = ElementTree.parse(ROOT / "docs" / "bilder" / "erp-germany-logo.svg").getroot()
		assert symbols["icon-erp-germany"].get("viewBox") == logo.get("viewBox")
		shapes = [(element.tag, element.attrib) for element in symbols["icon-erp-germany"].iter()][1:]
		assert shapes == [(element.tag, element.attrib) for element in logo.iter()][1:]
		fills = [path.get("fill") for path in symbols["icon-erp-germany"].iter(f"{SVG}path")]
		assert fills == ["#FFCC00", "#DD0000", "#111111"]

	def test_the_rail_and_the_sidebar_show_the_icon_of_the_app(self):
		dock, sidebar = read_json(DOCK), read_json(SIDEBAR)
		(entry,) = dock["items"]
		assert entry["icon"] == sidebar["header_icon"] == "erp-germany"
		assert symbol(entry["icon"]) in own_symbols()

	def test_every_entry_of_the_sidebar_has_its_own_icon_the_desk_has(self):
		items = read_json(SIDEBAR)["items"]
		icons = [item["icon"] for item in items]
		assert len(icons) == len(set(icons))
		assert [icon for icon in icons if symbol(icon) not in DESK_SYMBOLS | own_symbols().keys()] == []

	def test_the_workspace_has_an_icon_the_desk_has(self):
		assert symbol(read_json(WORKSPACE)["icon"]) in DESK_SYMBOLS


class TestMenu:
	def test_the_rail_of_erpnext_gets_one_entry_for_the_sidebar(self):
		dock = read_json(DOCK)
		assert {key: dock[key] for key in ("name", "app", "mount_on", "standard", "user")} == {
			"name": "erp_germany",
			"app": "erp_germany",
			"mount_on": "erpnext",
			"standard": 1,
			"user": "",
		}
		(entry,) = dock["items"]
		assert (entry["link_type"], entry["link_to"], entry["title"]) == (
			"Sidebar",
			"ERP-Germany",
			"ERP-Germany",
		)

	def test_the_sidebar_belongs_to_the_module_and_links_the_workspace_and_the_settings(self):
		sidebar = read_json(SIDEBAR)
		assert {key: sidebar[key] for key in ("name", "module", "app", "standard", "title")} == {
			"name": "ERP-Germany",
			"module": "ERP-Germany",
			"app": "erp_germany",
			"standard": 1,
			"title": "ERP-Germany",
		}
		assert [
			(item["type"], item["link_type"], item["link_to"], item["label"]) for item in sidebar["items"]
		] == [
			("Link", "Workspace", "ERP-Germany", "ERP-Germany"),
			("Link", "DocType", "Document Numbering Settings", "Document Numbering"),
			("Link", "DocType", "German Baseline", "German Baseline"),
		]

	def test_the_workspace_is_public_for_every_user_of_the_desk(self):
		workspace = read_json(WORKSPACE)
		assert {
			key: workspace[key] for key in ("name", "label", "title", "module", "public", "standard")
		} == {
			"name": "ERP-Germany",
			"label": "ERP-Germany",
			"title": "ERP-Germany",
			"module": "ERP-Germany",
			"public": 1,
			"standard": 1,
		}
		assert workspace["roles"] == []
		assert (workspace["for_user"], workspace["is_hidden"]) == ("", 0)
		assert (
			workspace["shortcuts"],
			workspace["links"],
			workspace["charts"],
			workspace["number_cards"],
		) == (
			[],
			[],
			[],
			[],
		)

	def test_the_workspace_shows_the_overview_and_ends_with_the_block_about_erp_germany(self):
		workspace = read_json(WORKSPACE)
		blocks = json.loads(workspace["content"])
		assert [(block["type"], block["data"]) for block in blocks] == [
			("custom_block", {"custom_block_name": overview.BLOCK, "col": 12}),
			("spacer", {"col": 12}),
			("custom_block", {"custom_block_name": about.BLOCK, "col": 12}),
		]
		assert len({block["id"] for block in blocks}) == len(blocks)
		assert workspace["custom_blocks"] == [
			{"custom_block_name": name, "label": name} for name in (overview.BLOCK, about.BLOCK)
		]


class TestBlocks:
	def test_the_blocks_are_fixtures_open_to_every_user_of_the_desk(self):
		assert sorted(path.name for path in FIXTURE.parent.iterdir()) == [FIXTURE.name]
		blocks = read_json(FIXTURE)
		assert [block["name"] for block in blocks] == list(BLOCKS)
		for block in blocks:
			assert {key: block[key] for key in ("doctype", "private", "roles")} == {
				"doctype": "Custom HTML Block",
				"private": 0,
				"roles": [],
			}
			assert remote(block["html"]) == []
			assert "http" not in block["script"] + (block["style"] or "")

	def test_each_block_gets_its_html_from_its_endpoint_with_a_get(self):
		for block in read_json(FIXTURE):
			method = BLOCKS[block["name"]]
			assert f'method: "{method}"' in block["script"]
			assert 'type: "GET"' in block["script"]
			assert "root_element.querySelector" in block["script"]

	def test_the_endpoints_render_in_the_language_of_the_user(self):
		for method in BLOCKS.values():
			source = (PACKAGE / (method.rpartition(".")[0].replace(".", "/") + ".py")).read_text(
				encoding="utf-8"
			)
			assert re.search(r'@frappe\.whitelist\(methods=\["GET"\]\)\ndef render\(\) -> str:', source)
			assert re.search(r"\.render\(\s*_,", source)


class TestTranslations:
	def test_every_label_of_the_menu_reads_in_german(self):
		labels = {read_json(WORKSPACE)["title"], read_json(DOCK)["items"][0]["title"]}
		labels |= {item["label"] for item in read_json(SIDEBAR)["items"]}
		assert sorted(labels - translations().keys()) == []

	def test_no_row_is_empty_or_twice(self):
		rows = (APP / "translations" / "de.csv").read_text(encoding="utf-8").splitlines()
		german = translations()
		assert len(rows) == len(german)
		assert [english for english, text in german.items() if not english.strip() or not text.strip()] == []

	def test_a_placeholder_survives_the_translation(self):
		for english, german in translations().items():
			assert english.count("{0}") == german.count("{0}"), english

	def test_a_german_row_says_it_in_german(self):
		same = {english for english, german in translations().items() if english == german}
		assert same <= {"ERP-Germany", "Community (Matrix)", "Name", "Liquidator"}
