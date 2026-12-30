"""Messages translate the app's own terms and show values as they are: the terms reach them as Term."""

from datetime import date

from erp_germany import baseline_items, identity_rules, numbering_rules
from erp_germany import identity_fields as fields
from erp_germany.terms import Term


def test_the_labels_of_the_child_tables_are_terms():
	assert all(isinstance(label, Term) for _doctype, label in fields.TABLES.values())


def test_an_overlap_names_its_table_as_a_term_and_its_rows_as_values():
	rows = [{"officer_name": "A", "role": fields.MANAGING_DIRECTOR, "from_date": date(2026, 1, 1)}] * 2
	(problem,) = identity_rules.check_periods({"officers": rows})
	assert problem.args[:2] == (1, 2) and isinstance(problem.args[2], Term)


def test_a_row_of_the_numbering_names_its_doctype_as_a_term():
	problems = numbering_rules.check_rows([{"document_type": "Sales Invoice", "series": ""}])
	named = [problem for problem in problems if problem.args == (1, "Sales Invoice")]
	assert named and all(isinstance(problem.args[1], Term) for problem in named)


def test_the_baseline_names_doctypes_as_terms_and_a_value_as_it_is():
	plan = baseline_items.plan_protection(["Sales Invoice"], [])
	assert all(isinstance(arg, Term) for change in plan.changes for arg in change.args)
	(change,) = baseline_items.plan_settings(
		"rounding", {("System Settings", "rounding_method"): "Banker's Rounding"}
	).changes
	doctype, _field, value, _target = change.args
	assert isinstance(doctype, Term) and not isinstance(value, Term)
