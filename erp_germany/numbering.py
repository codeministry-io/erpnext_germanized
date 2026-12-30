"""Document numbering per company on the site: the variable DOCPREFIX of naming series and Document Naming Rules, the
Document Naming Rules that the Document Numbering Settings stand for, the counter of a deleted document named by one of
them, and the numbers of customers and suppliers as their IDs within a range (docs/schnittstellen.md).

A Document Naming Rule belongs to the settings only through the link in its row; rules a user made, even with
DOCPREFIX, are never changed or disabled by them."""

import frappe
from frappe.model.naming import parse_naming_series

from erp_germany import display
from erp_germany import numbering_rules as rules
from erp_germany.terms import Term

NAMING_RULE = "Document Naming Rule"
TITLE_IN_LINK = "show_title_field_in_link"
MODULE = "ERP-Germany"


def document_prefix(doc, part: str | None = None) -> str:
	"""naming_series_variables: DOCPREFIX is the prefix of the document's company; empty without a company."""
	company = doc.get("company") if doc else None
	if not company:
		return ""
	values = frappe.get_cached_value("Company", company, ["document_prefix", "abbr"]) or (None, None)
	return rules.prefix_for(*values)


def throw(problems: list) -> None:
	if problems:
		frappe.throw("<br>".join(display.message(problem.message, problem.args) for problem in problems))


def validate_company(doc, method=None):
	"""doc_events: Company.validate, the format of the document prefix."""
	throw(rules.check_prefix(doc.get("document_prefix")))


def numbered_by_company(doctype: str) -> bool:
	field = frappe.get_meta(doctype).get_field("company")
	return bool(field and field.fieldtype == "Link" and field.options == "Company")


def _own_rules(settings) -> set[str]:
	return {row.naming_rule for row in settings.documents if row.naming_rule}


def _competing_rules(settings) -> list[rules.Problem]:
	"""A user's enabled rule without conditions at the priority of the settings or above names every document of its
	type before the settings' rule could; Frappe would also refuse a second rule of equal priority and conditions."""
	own = _own_rules(settings)
	problems = []
	for number, row in enumerate(settings.documents, 1):
		if not row.enabled or not row.document_type:
			continue
		for rule in frappe.get_all(
			NAMING_RULE,
			filters={"document_type": row.document_type, "disabled": 0, "priority": [">=", rules.PRIORITY]},
			pluck="name",
		):
			if rule in own or frappe.db.exists("Document Naming Rule Condition", {"parent": rule}):
				continue
			problems.append(
				rules.Problem(
					"Row {0}: the Document Naming Rule {1} names every {2} without a condition at priority {3} or above; disable it or give it a condition before numbering {2} here.",
					(number, rule, row.document_type, rules.PRIORITY),
				)
			)
	return problems


def validate_settings(settings) -> None:
	rows = [row.as_dict() for row in settings.documents]
	problems = rules.check_rows(rows) + rules.check_ranges(settings.as_dict())
	for number, row in enumerate(rows, 1):
		if row.get("document_type") and not numbered_by_company(row["document_type"]):
			problems.append(
				rules.Problem(
					"Row {0}: {1} has no field company that links a Company.", (number, row["document_type"])
				)
			)
	throw(problems + _competing_rules(settings))


def sync_rules(settings) -> None:
	"""One Document Naming Rule per row, enabled with the row; a rule whose row was removed is disabled. Rules are the
	settings' only through the links of their rows, now or before this save."""
	before = settings.get_doc_before_save()
	previous = _own_rules(before) if before else set()
	used = set()
	for row in settings.documents:
		values = {
			"document_type": row.document_type,
			"prefix": rules.rule_prefix(row.series.strip()),
			"prefix_digits": row.digits,
			"priority": rules.PRIORITY,
			"disabled": 0 if row.enabled else 1,
		}
		if row.naming_rule and frappe.db.exists(NAMING_RULE, row.naming_rule):
			rule = frappe.get_doc(NAMING_RULE, row.naming_rule)
			# The rule clears the cached rules only of its new document type.
			frappe.cache_manager.clear_doctype_map(NAMING_RULE, rule.document_type)
			rule.update(values)
			rule.save(ignore_permissions=True)
		else:
			rule = frappe.get_doc({"doctype": NAMING_RULE, **values}).insert(ignore_permissions=True)
			row.db_set("naming_rule", rule.name, update_modified=False)
		used.add(rule.name)
	for name in sorted(previous - used):
		if frappe.db.exists(NAMING_RULE, name):
			frappe.db.set_value(NAMING_RULE, name, "disabled", 1)
			frappe.cache_manager.clear_doctype_map(
				NAMING_RULE, frappe.db.get_value(NAMING_RULE, name, "document_type")
			)


def sync_party_titles(settings) -> None:
	"""A party numbered by its ID shows its name in links; switched off, the property this app set goes again."""
	for doctype, (enabled, _start, _end) in rules.PARTIES.items():
		name = f"{doctype}-main-{TITLE_IN_LINK}"
		if settings.get(enabled):
			if not frappe.db.exists("Property Setter", name):
				frappe.get_doc(
					{
						"doctype": "Property Setter",
						"name": name,
						"doctype_or_field": "DocType",
						"doc_type": doctype,
						"property": TITLE_IN_LINK,
						"property_type": "Check",
						"value": "1",
						"module": MODULE,
					}
				).insert(ignore_permissions=True)
		elif frappe.db.get_value("Property Setter", name, "module") == MODULE:
			frappe.delete_doc("Property Setter", name, ignore_permissions=True, force=True)
		frappe.clear_cache(doctype=doctype)


def sync_party_counters(settings) -> dict[str, int]:
	"""Seeds the counter of each enabled range on saving, behind the highest number in use, so that the first two new
	parties do not both create it; a counter never moves backwards."""
	counters = {}
	for doctype, (enabled, start, end) in rules.PARTIES.items():
		if not settings.get(enabled):
			continue
		low, high = int(settings.get(start)), int(settings.get(end))
		names = frappe.get_all(doctype, pluck="name")
		wanted = rules.counter_for(low, rules.highest_in_range(names, low, high))
		key = _series_key(doctype)
		counters[doctype] = max(wanted, _counter(key) or 0)
		_set_counter(key, counters[doctype])
	return counters


@frappe.whitelist(methods=["GET"])
def proposed_document_types() -> list[dict]:
	"""Every submittable DocType with a company link, with the series it would number by: what the settings' button
	Add All Document Types adds."""
	frappe.only_for("System Manager")
	found = []
	for doctype in frappe.get_all(
		"DocType", filters={"is_submittable": 1, "istable": 0, "issingle": 0}, pluck="name", order_by="name"
	):
		if not numbered_by_company(doctype):
			continue
		meta = frappe.get_meta(doctype)
		series_field = meta.get_field("naming_series")
		default = ""
		if series_field:
			default = series_field.default or (series_field.options or "").split("\n")[0]
		found.append(
			{
				"document_type": doctype,
				"series": rules.propose_series(doctype, default, meta.autoname),
				"digits": 5,
			}
		)
	return found


def _series_key(doctype: str) -> str:
	return f"erp_germany.{doctype}"


def _counter(key: str) -> int | None:
	found = frappe.db.sql("select `current` from `tabSeries` where `name`=%s for update", (key,))
	return int(found[0][0]) if found and found[0][0] is not None else None


def _set_counter(key: str, value: int) -> None:
	if _counter(key) is None:
		frappe.db.sql("insert into `tabSeries` (`name`, `current`) values (%s, %s)", (key, value))
	else:
		frappe.db.sql("update `tabSeries` set `current`=%s where `name`=%s", (value, key))


def _rule_counter(doc) -> tuple[str, int] | None:
	"""The counter key and the number of a document that a rule of the settings named."""
	settings = frappe.get_cached_doc(rules.SETTINGS)
	for row in settings.documents:
		if row.document_type != doc.doctype or not row.naming_rule:
			continue
		prefix_pattern = frappe.db.get_value(NAMING_RULE, row.naming_rule, "prefix")
		if not prefix_pattern:
			continue
		# The year in the prefix is that of the day the name is resolved; only its length is the same on another day.
		length = len(parse_naming_series(prefix_pattern, doc=doc))
		prefix, number = rules.split_name(doc.name, length, row.digits)
		if prefix is not None:
			return prefix, number
	return None


def revert_counter(doc, method=None) -> None:
	"""doc_events: on_trash of every DocType. A draft named by a rule of the settings gives its number back when it is
	the last of its prefix, as Frappe does for a naming series; an older one leaves a gap, as there. A submitted or
	cancelled document keeps its number, because somebody outside may already hold it: its counter is remembered here
	and restored by keep_counter."""
	if not doc.get("name") or doc.doctype in (NAMING_RULE, rules.SETTINGS):
		return
	found = _rule_counter(doc)
	if found is None:
		return
	prefix, number = found
	if doc.get("docstatus") != 0:
		doc.flags.erp_germany_counter = (prefix, _counter(prefix))
	elif _counter(prefix) == number:
		frappe.db.sql("update `tabSeries` set `current` = `current` - 1 where `name`=%s", (prefix,))


def keep_counter(doc, method=None) -> None:
	"""doc_events: after_delete of every DocType. Frappe reverts the counter by the document's naming series after
	on_trash, which hits the counter of a rule whose prefix has the same length; for a submitted or cancelled document
	the counter remembered by revert_counter is set back."""
	held = doc.flags.get("erp_germany_counter")
	if not held or held[1] is None:
		return
	prefix, current = held
	if (_counter(prefix) or 0) < current:
		_set_counter(prefix, current)


def next_party_number(doctype: str, start: int, end: int) -> str:
	"""The next free number of the range; numbers taken by hand are skipped."""
	key = _series_key(doctype)
	number = rules.counter_for(start, _counter(key)) + 1
	while number <= end and frappe.db.exists(doctype, str(number)):
		number += 1
	if number > end:
		frappe.throw(display.message("The range of {0} numbers up to {1} is used up.", (Term(doctype), end)))
	_set_counter(key, number)
	return str(number)


def number_party(doc, method=None):
	"""doc_events: Customer and Supplier autoname, after ERPNext's own: the next number of the range as the ID."""
	enabled, start, end = rules.PARTIES[doc.doctype]
	settings = frappe.get_cached_doc(rules.SETTINGS)
	if settings.get(enabled):
		doc.name = next_party_number(doc.doctype, int(settings.get(start)), int(settings.get(end)))


@frappe.whitelist(methods=["POST"])
def align_party_counters() -> dict:
	"""Puts the counter of each enabled range behind the highest number in use, never backwards; returns the
	counters."""
	frappe.only_for("System Manager")
	return sync_party_counters(frappe.get_doc(rules.SETTINGS))
