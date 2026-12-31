"""The German baseline without a site: the items, and the changes each would make from what a site holds. Every date
is fixed."""

import ast
from datetime import date
from pathlib import Path

from app_markup import translations
from erp_germany import baseline_items as items

TODAY = date(2027, 3, 15)


def year(name, start, end):
	return {"name": name, "year_start_date": start, "year_end_date": end}


def every_plan() -> list[items.Plan]:
	"""Plans that reach every message the items can show."""
	return [
		items.plan_settings(
			"rounding", {("System Settings", "rounding_method"): "Banker's Rounding (legacy)"}
		),
		items.plan_settings("rounding", {}),
		items.plan_fiscal_years([year("2028-2029", date(2028, 7, 1), date(2029, 6, 30))], TODAY),
		items.plan_unit_codes(False, [], {}, []),
		items.plan_unit_codes(True, ["Hour"], {"HUR": "c1"}, []),
		items.plan_payment_terms([], []),
		items.plan_protection(["Sales Invoice"], []),
		items.plan_delete_rights({"Sales Invoice": {"Accounts Manager": True}}, ["Settings"]),
		items.plan_private_rights([]),
		items.plan_settings("rounding", {("System Settings", "rounding_method"): None}, True),
	]


class TestItems:
	def test_the_items_in_their_order(self):
		assert items.KEYS == (
			"rounding",
			"immutable_ledger",
			"fiscal_years",
			"unit_codes",
			"payment_terms",
			"protect_attachments",
			"delete_rights",
			"private_rights",
			"derived_first_days",
		)

	def test_rows_keep_their_switches_and_follow_the_items(self):
		rows = items.rows_for([{"item": "fiscal_years", "enabled": 0}, {"item": "gone", "enabled": 1}])
		assert [row["item"] for row in rows] == list(items.KEYS)
		assert [row["enabled"] for row in rows] == [1, 1, 0, 1, 1, 1, 1, 1, 1]
		assert rows[0]["title"] == "Commercial rounding"

	def test_an_item_without_a_row_is_switched_on(self):
		assert items.enabled_keys([]) == list(items.KEYS)
		assert items.enabled_keys([{"item": "rounding", "enabled": 0}]) == list(items.KEYS[1:])


class TestSettings:
	def test_a_setting_that_differs_is_changed(self):
		plan = items.plan_settings(
			"immutable_ledger",
			{
				("Accounts Settings", "enable_immutable_ledger"): 0,
				("Accounts Settings", "delete_linked_ledger_entries"): 0,
			},
		)
		assert plan.changes == [
			items.Change(
				"set",
				("Accounts Settings", "enable_immutable_ledger", 1),
				"{0}: {1} from {2} to {3}",
				("Accounts Settings", "enable_immutable_ledger", 0, 1),
			)
		]

	def test_a_setting_that_matches_stays(self):
		plan = items.plan_settings(
			"rounding", {("System Settings", "rounding_method"): "Commercial Rounding"}
		)
		assert (plan.available, plan.changes) == (True, [])

	def test_an_empty_setting_differs(self):
		plan = items.plan_settings("rounding", {("System Settings", "rounding_method"): None})
		assert plan.changes[0].args[2] is None

	def test_a_missing_setting_makes_the_item_unavailable(self):
		plan = items.plan_settings("rounding", {})
		assert (plan.available, plan.reason) == (False, "The site lacks a setting of this item.")


class TestPrivateRights:
	def test_a_site_where_nobody_may_read_level_1(self):
		plan = items.plan_private_rights([])
		assert [change.action for change in plan.changes] == ["note", "private"]
		assert plan.changes[1].target == items.PRIVATE_ROLES

	def test_a_site_where_a_role_may(self):
		assert items.plan_private_rights(["Accounts Manager"]).changes == []


class TestRoundingWarning:
	def test_a_site_with_ledger_entries_is_warned(self):
		current = {("System Settings", "rounding_method"): "Banker's Rounding"}
		plan = items.plan_settings("rounding", current, has_ledger_entries=True)
		assert [change.action for change in plan.changes] == ["note", "set"]
		assert plan.changes[0].message == items.ROUNDING_WARNING

	def test_no_warning_without_a_change(self):
		current = {("System Settings", "rounding_method"): "Commercial Rounding"}
		assert items.plan_settings("rounding", current, has_ledger_entries=True).changes == []


class TestFiscalYears:
	def test_this_year_and_the_next(self):
		plan = items.plan_fiscal_years([], TODAY)
		assert [change.target for change in plan.changes] == [
			("2027", date(2027, 1, 1), date(2027, 12, 31)),
			("2028", date(2028, 1, 1), date(2028, 12, 31)),
		]

	def test_an_existing_calendar_year_stays_whatever_its_name(self):
		plan = items.plan_fiscal_years([year("GJ 2027", date(2027, 1, 1), date(2027, 12, 31))], TODAY)
		assert [change.target[0] for change in plan.changes] == ["2028"]

	def test_a_fiscal_year_that_covers_part_of_the_year_is_only_noted(self):
		plan = items.plan_fiscal_years([year("2027-2028", date(2027, 7, 1), date(2028, 6, 30))], TODAY)
		assert [(change.action, change.args) for change in plan.changes] == [
			("note", (2027, "2027-2028")),
			("note", (2028, "2027-2028")),
		]


class TestUnitCodes:
	def test_without_the_code_list_the_item_is_unavailable(self):
		plan = items.plan_unit_codes(False, ["Hour"], {}, [])
		assert not plan.available and plan.reason.startswith("Import a code list of units")

	def test_units_get_their_codes(self):
		plan = items.plan_unit_codes(
			True, ["Hour", "Nos", "Kg", "Bundle"], {"HUR": "c1", "H87": "c2"}, ["Nos"]
		)
		assert [change.target for change in plan.changes] == [("c1", "Hour")]

	def test_every_unit_has_a_code_of_three_characters_at_most(self):
		assert all(1 < len(code) <= 3 and code.isalnum() for code in items.UNIT_CODES.values())


class TestPaymentTerms:
	def test_missing_terms_and_templates(self):
		plan = items.plan_payment_terms(["7 Tage netto"], ["7 Tage netto", "14 Tage netto"])
		assert [(change.action, change.target[0]) for change in plan.changes] == [
			("term", "Sofort ohne Abzug"),
			("template", "Sofort ohne Abzug"),
			("term", "14 Tage netto"),
			("term", "30 Tage netto"),
			("template", "30 Tage netto"),
		]

	def test_each_term_comes_before_its_template(self):
		actions = [change.action for change in items.plan_payment_terms([], []).changes]
		assert actions == ["term", "template"] * len(items.PAYMENT_TERMS)


class TestBookedDocuments:
	def test_the_booked_vouchers_of_the_site_and_of_other_apps(self):
		found = items.booked_doctypes(
			["Sales Invoice", "Journal Entry", "VAT Return"],
			["VAT Return", "Sales Invoice", "Settings", "Settings"],
		)
		assert found == (["Sales Invoice", "Journal Entry", "VAT Return"], ["Settings"])

	def test_what_the_hook_names_but_is_not_submittable_is_listed(self):
		plan = items.plan_protection(["Sales Invoice"], [], ["Settings"])
		assert [(change.action, change.args) for change in plan.changes] == [
			("note", ("Settings",)),
			("protect", ("Sales Invoice",)),
		]
		rights = items.plan_delete_rights({}, ["Settings"])
		assert [change.action for change in rights.changes] == ["note"]

	def test_protection_for_those_without(self):
		plan = items.plan_protection(["Sales Invoice", "Journal Entry"], ["Journal Entry"])
		assert [change.target for change in plan.changes] == [("Sales Invoice",)]

	def test_only_the_draft_role_keeps_the_delete_right(self):
		plan = items.plan_delete_rights(
			{
				"Sales Invoice": {"Accounts User": True, "Accounts Manager": True, "Auditor": False},
				"Journal Entry": {items.ROLE: True, "Accounts User": False},
			}
		)
		assert [(change.action, change.target) for change in plan.changes] == [
			("revoke", ("Sales Invoice", "Accounts Manager")),
			("revoke", ("Sales Invoice", "Accounts User")),
			("grant", ("Sales Invoice", items.ROLE)),
			("note", ()),
			("note", (items.ROLE,)),
		]
		assert plan.changes[-2].message == items.CUSTOM_RULES

	def test_an_assigned_role_needs_no_warning(self):
		plan = items.plan_delete_rights({"Journal Entry": {"Accounts User": True}}, role_assigned=True)
		assert [change.action for change in plan.changes] == ["revoke", "grant", "note"]

	def test_nothing_to_change_needs_no_notes(self):
		assert items.plan_delete_rights({"Journal Entry": {items.ROLE: True}}).changes == []


class TestGerman:
	def test_every_item_and_change_reads_in_german(self):
		texts = {text for item in items.ITEMS for text in (item.title, item.description)}
		for plan in every_plan():
			texts |= {change.message for change in plan.changes}
			if plan.reason:
				texts.add(plan.reason)
		assert len(texts) > 20
		assert sorted(texts - translations().keys()) == []


def page_texts() -> set[str]:
	"""Every text the page German Baseline shows from baseline_items: the title and description of each item and the
	texts of the changes, reasons and notes of the preview."""
	tree = ast.parse(Path(items.__file__).read_text(encoding="utf-8"))
	found = {item.title for item in items.ITEMS} | {item.description for item in items.ITEMS}
	for node in ast.walk(tree):
		if isinstance(node, ast.Call) and getattr(node.func, "id", "") in {"Change", "Plan"}:
			found |= {
				arg.value
				for arg in node.args[2:3]
				if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
			}
		if isinstance(node, ast.Assign) and all(
			isinstance(target, ast.Name) and target.id.isupper() for target in node.targets
		):
			value = node.value
			if isinstance(value, ast.Constant) and isinstance(value.value, str) and value.value.endswith("."):
				found.add(value.value)
	return found


class TestPageInGerman:
	def test_every_text_of_the_page_has_a_german_translation(self):
		texts = page_texts()
		assert {"Commercial rounding", "Rights on personal and tax data"} <= texts and len(texts) > 25
		assert sorted(texts - translations().keys()) == []


class TestDerivedFirstDays:
	def test_each_derived_row_is_a_note_without_names(self):
		rows = [
			(
				"Muster GmbH",
				"officers",
				{
					"officer_name": "Erika Mustermann",
					"role": "Managing Director",
					"from_date": date(2026, 1, 1),
				},
			),
			(
				"Muster GmbH",
				"tax_registrations",
				{"kind": "Tax Number", "number": "97/815/08154", "valid_from": date(2020, 1, 1)},
			),
			(
				"Muster GmbH",
				"establishments",
				{"municipality_key": "11000000", "from_date": date(2020, 1, 1)},
			),
			(
				"Muster GmbH",
				"shareholders",
				{"shareholder_name": "Muster Holding", "kind": "Corporation", "from_date": date(2020, 1, 1)},
			),
			("Muster GmbH", "tax_regimes", {"from_date": date(2020, 1, 1)}),
		]
		plan = items.plan_derived_first_days(rows)
		assert plan.key == "derived_first_days" and all(change.action == "note" for change in plan.changes)
		assert [change.args[2] for change in plan.changes] == [
			"Managing Director",
			"Tax Number",
			"11000000",
			"Corporation",
			"Tax Regime",
		]
		assert plan.changes[0].args[3] == date(2026, 1, 1) and plan.changes[1].args[3] == date(2020, 1, 1)
		texts = repr([change.args for change in plan.changes])
		assert "Erika" not in texts and "Muster Holding" not in texts and "97/815" not in texts

	def test_no_derived_rows_no_notes(self):
		assert items.plan_derived_first_days([]).changes == []
