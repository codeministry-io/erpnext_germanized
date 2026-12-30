"""Document numbering per company, checked on a site: the variable DOCPREFIX for two companies, a Document Naming Rule
per enabled row of the Document Numbering Settings next to a user's own rules, an amended document, the counter of a
deleted draft, the proposal of every submittable document type with a company, and customer numbers within a range. It
uses the companies of site_identity and leaves every rule and range of the settings switched off again, because later
checks of the site test name documents and customers the way ERPNext does."""

import re

import frappe
from frappe.model.naming import parse_naming_series, set_new_name

from erp_germany import numbering
from erp_germany import numbering_rules as rules
from erp_germany.tests.site_identity import (
	ABBR,
	COMPANY,
	PARTNERSHIP,
	PARTNERSHIP_ABBR,
	make_company,
	without_chart,
)

PREFIX = "MIG-"
CONTRA = "Contra Entry"


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def refused(change) -> str:
	try:
		change()
	except frappe.ValidationError as error:
		return str(error)
	finally:
		frappe.db.rollback()
	raise AssertionError("the change was accepted")


def check_variable() -> dict:
	make_company()
	make_company(PARTNERSHIP, PARTNERSHIP_ABBR)
	frappe.db.set_value("Company", PARTNERSHIP, "document_prefix", "")
	fallback = parse_naming_series(".DOCPREFIX.X-", doc=frappe._dict(company=PARTNERSHIP))
	expect(fallback == f"{PARTNERSHIP_ABBR}-X-", f"without a document prefix the series reads {fallback}")
	company = frappe.get_doc("Company", COMPANY)
	company.document_prefix = PREFIX
	company.save(ignore_permissions=True)
	found = parse_naming_series(".DOCPREFIX.X-", doc=frappe._dict(company=COMPANY))
	expect(found == f"{PREFIX}X-", f"with the document prefix the series reads {found}")
	expect(parse_naming_series(".DOCPREFIX.X-", doc=frappe._dict()) == "X-", "a document without company")
	frappe.db.commit()

	def wrong_prefix():
		company.document_prefix = "-MIG"
		company.save(ignore_permissions=True)

	refused(wrong_prefix)
	return {"fallback": fallback, "prefix": found, "abbr": ABBR}


def new_journal_entry_name(company: str = COMPANY, voucher_type: str = "Journal Entry") -> str:
	entry = frappe.new_doc("Journal Entry")
	entry.company = company
	entry.voucher_type = voucher_type
	set_new_name(entry)
	return entry.name


def draft_journal_entry(company: str = COMPANY, docstatus: int = 0) -> str:
	"""A journal entry stored as it is, named by the rules, without the accounts a saved one needs; a draft, or with
	docstatus 2 one that was submitted and cancelled."""
	entry = frappe.new_doc("Journal Entry")
	entry.update(
		{
			"company": company,
			"voucher_type": "Journal Entry",
			"posting_date": "2026-07-01",
			"docstatus": docstatus,
		}
	)
	set_new_name(entry)
	entry.set_user_and_timestamp()
	entry.db_insert()
	return entry.name


def user_rule(prefix: str, priority: int, condition: tuple | None = None) -> str:
	rule = frappe.get_doc(
		{
			"doctype": "Document Naming Rule",
			"document_type": "Journal Entry",
			"prefix": prefix,
			"prefix_digits": 4,
			"priority": priority,
			"conditions": [{"field": condition[0], "condition": "=", "value": condition[1]}]
			if condition
			else [],
		}
	).insert(ignore_permissions=True)
	return rule.name


def settings_with(rows: list[dict]):
	settings = frappe.get_doc(rules.SETTINGS)
	settings.set("documents", rows)
	settings.save(ignore_permissions=True)
	settings.reload()
	return settings


def check_documents() -> dict:
	proposed = {row["document_type"]: row for row in numbering.proposed_document_types()}
	for doctype in ("Sales Invoice", "Purchase Invoice", "Journal Entry", "Payment Entry"):
		expect(doctype in proposed, f"the proposal lacks {doctype}")
	expect(
		proposed["Sales Invoice"]["series"] == "ACC-SINV-.YYYY.-",
		f"Sales Invoice is proposed with {proposed['Sales Invoice']}",
	)
	expect(all(numbering.numbered_by_company(doctype) for doctype in proposed), "a proposal without company")
	contra = user_rule(".DOCPREFIX.CONTRA-", 200, ("voucher_type", CONTRA))
	frappe.db.commit()
	row = {"document_type": "Journal Entry", "series": "JV-.YYYY.-", "digits": 5, "enabled": 1}
	settings = settings_with([row])
	rule = frappe.get_doc("Document Naming Rule", settings.documents[0].naming_rule)
	expect(
		(rule.document_type, rule.prefix, rule.prefix_digits, rule.disabled)
		== ("Journal Entry", ".DOCPREFIX.JV-.YYYY.-", 5, 0),
		f"the rule is {rule.as_dict()}",
	)
	first, second = new_journal_entry_name(), new_journal_entry_name()
	expect(re.fullmatch(rf"{PREFIX}JV-[0-9]{{4}}-[0-9]{{5}}", first), f"a journal entry is named {first}")
	expect(int(second[-5:]) == int(first[-5:]) + 1, f"the next journal entry is named {second}")
	other = new_journal_entry_name(PARTNERSHIP)
	expect(other.startswith(f"{PARTNERSHIP_ABBR}-JV-"), f"the partnership's journal entry is named {other}")
	expect(int(other[-5:]) == 1, f"the partnership counts on its own: {other}")
	contra_name = new_journal_entry_name(COMPANY, CONTRA)
	expect(contra_name.startswith(f"{PREFIX}CONTRA-"), f"the user's conditional rule named {contra_name}")
	amended = frappe.new_doc("Journal Entry")
	amended.update({"company": COMPANY, "voucher_type": "Journal Entry", "amended_from": second})
	set_new_name(amended)
	expect(amended.name == f"{second}-1", f"the amendment of {second} is named {amended.name}")
	frappe.db.commit()

	latest = draft_journal_entry()
	frappe.delete_doc("Journal Entry", latest, ignore_permissions=True, force=True)
	reused = draft_journal_entry()
	expect(reused == latest, f"after deleting the latest draft {latest} the next one is {reused}")
	newer = draft_journal_entry()
	frappe.delete_doc("Journal Entry", reused, ignore_permissions=True, force=True)
	after_gap = new_journal_entry_name()
	expect(
		int(after_gap[-5:]) == int(newer[-5:]) + 1, f"deleting an older draft moved the counter: {after_gap}"
	)
	cancelled = draft_journal_entry(docstatus=2)
	frappe.delete_doc("Journal Entry", cancelled, ignore_permissions=True, force=True)
	after_cancelled = new_journal_entry_name()
	expect(
		int(after_cancelled[-5:]) == int(cancelled[-5:]) + 1,
		f"deleting the latest cancelled entry {cancelled} gave its number back: {after_cancelled}",
	)
	frappe.db.commit()

	settings = settings_with([row | {"enabled": 0, "naming_rule": rule.name}])
	expect(
		frappe.db.get_value("Document Naming Rule", rule.name, "disabled") == 1,
		"the disabled row kept its rule",
	)
	plain = new_journal_entry_name()
	expect(not plain.startswith(PREFIX), f"without the rule a journal entry is named {plain}")
	settings_with([])
	expect(
		frappe.db.get_value("Document Naming Rule", contra, "disabled") == 0,
		"saving disabled the user's rule",
	)
	frappe.db.commit()

	blocking = user_rule("OWN-", rules.PRIORITY)
	frappe.db.commit()
	message = refused(lambda: settings_with([row]))
	expect(blocking in message and "condition" in message, f"the user's unconditional rule gave: {message}")
	frappe.delete_doc("Document Naming Rule", blocking, ignore_permissions=True, force=True)
	frappe.delete_doc("Document Naming Rule", contra, ignore_permissions=True, force=True)
	frappe.db.commit()
	refused(lambda: settings_with([{"document_type": "Customer", "series": "C-", "digits": 5, "enabled": 1}]))
	return {"named": first, "partnership": other, "contra": contra_name, "reused": reused, "plain": plain}


def check_parties() -> dict:
	if not frappe.db.exists("Customer", "10041"):
		taken = frappe.new_doc("Customer")
		taken.update({"name": "10041", "customer_name": "Muster Kunde GmbH", "customer_type": "Company"})
		taken.set_user_and_timestamp()
		taken.db_insert()
	settings = frappe.get_doc(rules.SETTINGS)
	settings.update({"number_customers": 1, "customer_from": 10000, "customer_to": 69999, "documents": []})
	settings.save(ignore_permissions=True)
	expect(frappe.get_meta("Customer").show_title_field_in_link, "customer links do not show the name")
	seeded = numbering._counter("erp_germany.Customer")
	expect(seeded == 10041, f"saving the settings seeded the counter at {seeded}")
	customer = frappe.new_doc("Customer")
	customer.update({"customer_name": "Muster Kundin", "customer_type": "Individual"})
	set_new_name(customer)
	expect(customer.name == "10042", f"the next customer is named {customer.name}")
	counters = numbering.align_party_counters()
	expect(counters == {"Customer": 10042}, f"aligning moved the counter backwards: {counters}")
	frappe.db.commit()
	settings.number_suppliers, settings.supplier_from, settings.supplier_to = 1, 60000, 99999
	refused(lambda: settings.save(ignore_permissions=True))
	settings = frappe.get_doc(rules.SETTINGS)
	settings.number_customers = 0
	settings.save(ignore_permissions=True)
	expect(not frappe.get_meta("Customer").show_title_field_in_link, "customer links still show the name")
	return {"counters": counters, "next": customer.name}


def run() -> dict:
	result = without_chart(
		lambda: {"variable": check_variable(), "documents": check_documents(), "parties": check_parties()}
	)
	frappe.db.commit()
	return result
