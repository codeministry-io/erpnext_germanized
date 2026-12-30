"""The seller's legal data in real e-invoices, checked on a site at the end of the site test: eu_einvoice generates and
validates an e-invoice of its own test invoice in every profile it offers, for a company with registered office,
register entry and Steuernummer, and each XML carries BT-30 and BT-32 and, in the profiles that have it, BT-33. A
profile that fails also without these data is reported as one eu_einvoice cannot generate for its test invoice.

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


def run() -> dict:
	from eu_einvoice.tests.scaffold import COMPANY_NAME
	from eu_einvoice.utils import EInvoiceProfile

	frappe.local.lang = "en"
	invoice = test_invoice()
	set_identity(COMPANY_NAME, IDENTITY)
	results = {}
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
		results[profile] = "valid"
	expect(results.get("EN 16931") == "valid", f"the e-invoices: {results}")
	return results
