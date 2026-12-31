"""The DocTypes of the app and the fields it adds to Company, read from the files without a bench: their module, their
fields as docs/schnittstellen.md names them, and a German text for every label, description, option and message."""

import json
import re

from app_markup import APP, ROOT, translations
from erp_germany import baseline_items, identity_rules, numbering_rules
from erp_germany import identity_fields as fields

DOCTYPES = APP / "erp_germany" / "doctype"
SOURCES = (
	"identity.py",
	"identity_rules.py",
	"legal_block.py",
	"install.py",
	"numbering.py",
	"numbering_rules.py",
	"baseline.py",
	"display.py",
)
SIDEBAR = APP / "erp_germany" / "sidebar" / "erp_germany" / "erp_germany.json"
SCRIPTS = sorted(DOCTYPES.glob("*/*.js")) + sorted((APP / "erp_germany" / "page").glob("*/*.js"))
INTERFACE = ROOT / "docs" / "schnittstellen.md"


def doctype(name: str) -> dict:
	folder = name.lower().replace(" ", "_")
	return json.loads((DOCTYPES / folder / f"{folder}.json").read_text(encoding="utf-8"))


def shipped() -> list[str]:
	return sorted(json.loads(path.read_text(encoding="utf-8"))["name"] for path in DOCTYPES.glob("*/*.json"))


def texts_of(field_list: list[dict]) -> set[str]:
	"""The texts of fields a user reads: labels, descriptions and the options of a translatable select."""
	found = set()
	for field in field_list:
		found |= {field[key] for key in ("label", "description") if field.get(key)}
		if field["fieldtype"] == "Select" and field.get("translatable", 1):
			found |= {option for option in field["options"].split("\n") if option}
	return found


def messages() -> set[str]:
	found = set()
	for name in SOURCES:
		source = (APP / name).read_text(encoding="utf-8")
		found |= set(re.findall(r'(?:\b_|Problem)\(\s*"([^"]+)"', source))
		found |= set(re.findall(r"\b_\('([^']+)'\)", source))
	for script in SCRIPTS:
		found |= set(re.findall(r'__\(\s*"([^"]+)"', script.read_text(encoding="utf-8")))
	found |= {value for value in vars(identity_rules).values() if isinstance(value, str) and "{0}" in value}
	found |= set(identity_rules.FORMAL.values())
	return found


class TestChildTables:
	def test_the_child_tables_of_company(self):
		assert {doctype for doctype, _label in fields.TABLES.values()} <= set(shipped())

	def test_each_child_table_belongs_to_the_module_and_holds_the_documented_fields(self):
		for table, (name, _label) in fields.TABLES.items():
			definition = doctype(name)
			assert (definition["module"], definition["istable"], definition["name"]) == (
				"ERP-Germany",
				1,
				name,
			)
			fieldnames = [field["fieldname"] for field in definition["fields"]]
			assert definition["field_order"] == fieldnames
			assert set(fields.ROW_FIELDS[table]) <= set(fieldnames), name

	def test_the_documented_fields_are_named_in_the_interface(self):
		interface = INTERFACE.read_text(encoding="utf-8")
		for table, (name, _label) in fields.TABLES.items():
			assert f"`{table}`, DocType „{name}“" in interface
			for fieldname in fields.ROW_FIELDS[table]:
				assert f"`{fieldname}`" in interface, fieldname

	def test_the_selects_offer_the_values_the_code_knows(self):
		selects = {
			("Company Officer", "role"): fields.OFFICER_ROLES,
			("Company Officer", "officer_kind"): fields.OFFICER_KINDS,
			("Company Officer", "representation"): fields.REPRESENTATION,
			("Company Shareholder", "kind"): fields.SHAREHOLDER_KINDS,
			("Company Tax Registration", "kind"): fields.REGISTRATION_KINDS,
			("Company Tax Registration", "scope"): fields.TAX_SCOPES,
			("Company Tax Regime", "vat_taxation"): fields.VAT_TAXATION,
		}
		for (name, fieldname), values in selects.items():
			(field,) = [field for field in doctype(name)["fields"] if field["fieldname"] == fieldname]
			assert field["options"].split("\n") == list(values)

	def test_the_dates_of_a_row(self):
		for table, (name, _label) in fields.TABLES.items():
			dates = {
				field["fieldname"]: field for field in doctype(name)["fields"] if field["fieldtype"] == "Date"
			}
			start, end = (
				("valid_from", "valid_to") if table == "tax_registrations" else ("from_date", "to_date")
			)
			assert set(dates) == {start, end}
			assert dates[start].get("reqd") == 1 and not dates[end].get("reqd")


class TestMenu:
	def test_every_doctype_a_user_opens_is_linked_in_the_sidebar(self):
		linked = {
			item["link_to"]
			for item in json.loads(SIDEBAR.read_text(encoding="utf-8"))["items"]
			if item["link_type"] == "DocType"
		}
		standalone = {name for name in shipped() if not doctype(name)["istable"]}
		assert standalone == linked

	def test_only_the_system_manager_changes_settings(self):
		for name in shipped():
			definition = doctype(name)
			if definition["issingle"]:
				writers = [rule["role"] for rule in definition["permissions"] if rule.get("write")]
				assert writers == ["System Manager"], name

	def test_the_german_baseline_is_read_by_the_accounts_manager_and_applied_by_the_system_manager(self):
		rules = {rule["role"]: rule for rule in doctype("German Baseline")["permissions"]}
		assert set(rules) == {"System Manager", "Accounts Manager"}
		assert rules["Accounts Manager"]["read"] == 1
		assert not any(rules["Accounts Manager"].get(right) for right in ("write", "create", "delete"))
		assert rules["System Manager"]["write"] == 1
		assert (baseline_items.READERS, baseline_items.APPLIERS) == (
			("System Manager", "Accounts Manager"),
			("System Manager",),
		)

	def test_others_reach_a_page_that_names_the_roles(self):
		page = json.loads(
			(APP / "erp_germany" / "page" / "german_baseline" / "german_baseline.json").read_text()
		)
		assert (page["name"], page["page_name"], page["roles"], page["standard"]) == (
			"german-baseline",
			"german-baseline",
			[],
			"Yes",
		)
		assert frappe_route_slug("German Baseline") == page["name"]


def frappe_route_slug(name: str) -> str:
	"""The route the desk gives a DocType: its name in lower case with hyphens."""
	return name.lower().replace(" ", "-")


class TestGerman:
	def test_every_text_of_the_child_tables_reads_in_german(self):
		texts = set()
		for name in shipped():
			texts |= texts_of(doctype(name)["fields"])
			texts.add(name)
		assert sorted(texts - translations().keys()) == []

	def test_every_text_of_the_company_fields_reads_in_german(self):
		texts = texts_of(
			fields.identity_fields(with_register=True) + numbering_rules.company_fields("x", "y")
		)
		assert sorted(texts - translations().keys()) == []

	def test_every_message_reads_in_german(self):
		found = messages()
		assert len(found) > 20
		assert sorted(found - translations().keys()) == []


class TestFirstDayDerived:
	def test_every_table_with_a_validity_has_the_marker_on_its_own_level(self):
		for table, (name, _label) in fields.TABLES.items():
			definition = doctype(name)
			by_name = {field["fieldname"]: field for field in definition["fields"]}
			marker, first_day = by_name["first_day_derived"], by_name[fields.FIRST_DAY[table]]
			assert (marker["fieldtype"], marker["label"], marker.get("default")) == (
				"Check",
				"First Day Derived",
				"0",
			)
			assert marker.get("permlevel", 0) == first_day.get("permlevel", 0), name
			assert not marker.get("read_only"), name
			assert "first_day_derived" in fields.ROW_FIELDS[table]
