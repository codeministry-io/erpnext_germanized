"""The seller's legal data in real e-invoices, checked on a site at the end of the site test: eu_einvoice generates and
validates an e-invoice of its own test invoice in every profile it offers, for a company with registered office,
register entry and Steuernummer, and each XML carries BT-30 and BT-32 and, in the profiles that have it, BT-33. A
profile that fails also without these data is reported as one eu_einvoice cannot generate for its test invoice. The
profile schemas do not check the business rules, so eu_einvoice's Schematron check runs on every XML: the legal data
may add no failed rule to those the same invoice has without them. An invoice with a line not subject to VAT (category
O) carries no VAT ID of the seller (BR-O-02).

It builds the test invoice of eu_einvoice (eu_einvoice.tests.helpers) from the masters of its test scaffold on the
records ERPNext's setup creates (groups, units, warehouse types) and a fiscal year; ERPNext's own test records, which the
helper would build first, need an empty test site."""

from xml.etree import ElementTree

import frappe

from erp_germany import einvoice_seller
from erp_germany import identity_fields as fields

RAM = "{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"
IDENTITY = {
	"registered_office": "Musterstadt",
	"register_type": "HRB",
	"register_number": "12345",
	"tax_registrations": [
		{
			"kind": fields.TAX_NUMBER,
			"scope": "VAT",
			"state": "Berlin",
			"number": "97/815/08154",
			"valid_from": "2020-01-01",
		}
	],
}
INVOICE_DATE = "2026-07-01"
EMPTY = {"registered_office": "", "register_type": "", "register_number": "", "tax_registrations": []}


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def set_identity(company: str, values: dict) -> None:
	doc = frappe.get_doc("Company", company)
	doc.update(values)
	doc.save(ignore_permissions=True)
	frappe.db.commit()


def seller_of(xml: bytes) -> dict:
	root = ElementTree.fromstring(xml)  # noqa: S314 -- the XML eu_einvoice just generated on this site
	seller = root.find(f".//{RAM}SellerTradeParty")
	return {
		"schemes": [
			(node.get("schemeID"), node.text)
			for node in seller.findall(f"{RAM}SpecifiedTaxRegistration/{RAM}ID")
		],
		"registration": seller.findtext(f"{RAM}SpecifiedLegalOrganization/{RAM}ID"),
		"description": seller.findtext(f"{RAM}Description"),
	}


def generate(invoice, profile: str) -> bytes:
	from eu_einvoice.european_e_invoice.einvoice import get_einvoice

	invoice.einvoice_profile = profile
	return get_einvoice(invoice)


def ensure_fiscal_year(day: str) -> None:
	if frappe.db.exists("Fiscal Year", {"year_start_date": ("<=", day), "year_end_date": (">=", day)}):
		return
	year = day[:4]
	frappe.get_doc(
		{
			"doctype": "Fiscal Year",
			"year": f"E-Invoice {year}",
			"year_start_date": f"{year}-01-01",
			"year_end_date": f"{year}-12-31",
		}
	).insert(ignore_permissions=True)


def test_invoice():
	"""The draft Sales Invoice of eu_einvoice.tests.helpers.ensure_embed_test_sales_invoice, for EN 16931, on records
	of ERPNext's setup instead of its test records."""
	from erpnext.setup.setup_wizard.operations import install_fixtures
	from eu_einvoice.tests import scaffold

	frappe.set_user("Administrator")
	install_fixtures.install(country="Germany")
	ensure_fiscal_year(INVOICE_DATE)
	company = scaffold.ensure_embed_test_company()
	scaffold.ensure_embed_test_customer()
	scaffold.ensure_embed_test_item()
	scaffold.ensure_embed_test_addresses()
	currency = frappe.db.get_value("Company", company, "default_currency")
	price_list = "E-Invoice Selling"
	if not frappe.db.exists("Price List", price_list):
		frappe.get_doc(
			{"doctype": "Price List", "price_list_name": price_list, "selling": 1, "currency": currency}
		).insert(ignore_permissions=True)
	invoice = frappe.new_doc("Sales Invoice")
	invoice.update(
		{
			"company": company,
			"customer": scaffold.CUSTOMER_NAME,
			"company_address": scaffold.embed_test_company_address(),
			"customer_address": scaffold.embed_test_customer_address(),
			"set_posting_time": 1,
			"posting_date": INVOICE_DATE,
			"due_date": INVOICE_DATE,
			"currency": currency,
			"debit_to": frappe.get_cached_value("Company", company, "default_receivable_account"),
			"selling_price_list": price_list,
			"price_list_currency": currency,
			"plc_conversion_rate": 1,
			"conversion_rate": 1,
			"einvoice_profile": "EN 16931",
			"company_tax_id": scaffold.COMPANY_TAX_ID,
			"tax_id": scaffold.CUSTOMER_TAX_ID,
		}
	)
	invoice.append(
		"items",
		{
			"item_code": scaffold.ITEM_CODE,
			"qty": 1,
			"rate": 100,
			"income_account": frappe.get_cached_value("Company", company, "default_income_account"),
		},
	)
	invoice.flags.ignore_permissions = True
	invoice.insert()
	return invoice


def schematron_errors(xml: bytes, profile: str) -> list[str]:
	"""The failed business rules of eu_einvoice's Schematron check for the profile; warnings left out."""
	from eu_einvoice.schematron import get_validation_errors
	from eu_einvoice.utils import EInvoiceProfile

	errors, _warnings = get_validation_errors(xml.decode("utf-8"), EInvoiceProfile(profile))
	return errors


NOT_SUBJECT_TO_VAT = "ERP-Germany Not Subject to VAT"


def not_subject_to_vat_category() -> str:
	"""A Tax Category that eu_einvoice maps to the VAT category O (not subject to VAT), as its own tests map one."""
	from eu_einvoice.european_e_invoice.einvoice import duty_tax_fee_category_codes

	if not frappe.db.exists("Tax Category", NOT_SUBJECT_TO_VAT):
		frappe.get_doc({"doctype": "Tax Category", "title": NOT_SUBJECT_TO_VAT}).insert(
			ignore_permissions=True
		)
	code_list = duty_tax_fee_category_codes.code_lists[0]
	if not frappe.db.exists("Code List", code_list):
		frappe.get_doc(doctype="Code List", __newname=code_list, title=code_list).insert(
			ignore_permissions=True
		)
	linked = frappe.db.exists(
		"Dynamic Link",
		{"parenttype": "Common Code", "link_doctype": "Tax Category", "link_name": NOT_SUBJECT_TO_VAT},
	)
	if not linked:
		frappe.get_doc(
			doctype="Common Code",
			code_list=code_list,
			title="O",
			common_code="O",
			applies_to=[{"link_doctype": "Tax Category", "link_name": NOT_SUBJECT_TO_VAT}],
		).insert(ignore_permissions=True)
	frappe.local.request_cache.clear()
	return NOT_SUBJECT_TO_VAT


def check_not_subject_to_vat(invoice) -> dict:
	"""On an invoice with a line not subject to VAT, eu_einvoice leaves out the seller's VAT ID (BR-O-02), and the hook
	must not add it back."""
	invoice.tax_category = not_subject_to_vat_category()
	try:
		xml = generate(invoice, "EN 16931")
	finally:
		invoice.tax_category = None
	seller = seller_of(xml)
	expect(
		all(scheme != "VA" for scheme, _value in seller["schemes"]), f"a category O invoice carries {seller}"
	)
	broken = [error for error in schematron_errors(xml, "EN 16931") if "BR-O-02" in error]
	expect(not broken, f"a category O invoice breaks BR-O-02: {broken}")
	return {"schemes": seller["schemes"]}


def run() -> dict:
	from eu_einvoice.tests.scaffold import COMPANY_NAME
	from eu_einvoice.utils import EInvoiceProfile

	frappe.local.lang = "en"
	invoice = test_invoice()
	set_identity(COMPANY_NAME, IDENTITY)
	results: dict = {}
	rules: dict = {}
	for profile in (member.value for member in EInvoiceProfile):
		try:
			xml = generate(invoice, profile)
		except Exception as error:
			set_identity(COMPANY_NAME, EMPTY)
			try:
				generate(invoice, profile)
			except Exception as without:
				results[profile] = f"not generated by eu_einvoice for its test invoice: {without}"
				continue
			finally:
				set_identity(COMPANY_NAME, IDENTITY)
			raise AssertionError(
				f"{profile} fails only with the legal data of the seller: {error}"
			) from error
		seller = seller_of(xml)
		allowed = einvoice_seller.PROFILES[profile]
		expect(("FC", "97/815/08154") in seller["schemes"], f"{profile} lacks BT-32: {seller}")
		expect(seller["registration"] == "HRB 12345", f"{profile} lacks BT-30: {seller}")
		if "description" in allowed:
			expect(
				(seller["description"] or "").startswith("Sitz: Musterstadt"),
				f"{profile} lacks BT-33: {seller}",
			)
		else:
			expect(not seller["description"], f"{profile} carries BT-33, which its schema lacks: {seller}")
		with_data = schematron_errors(xml, profile)
		set_identity(COMPANY_NAME, EMPTY)
		try:
			without_data = schematron_errors(generate(invoice, profile), profile)
		finally:
			set_identity(COMPANY_NAME, IDENTITY)
		added = sorted(set(with_data) - set(without_data))
		expect(not added, f"the seller's legal data break business rules of {profile}: {added}")
		rules[profile] = {"failed": len(with_data), "failed without the legal data": len(without_data)}
		results[profile] = "valid"
	expect(results.get("EN 16931") == "valid", f"the e-invoices: {results}")
	results["business rules"] = rules
	results["not subject to VAT"] = check_not_subject_to_vat(invoice)
	return results
