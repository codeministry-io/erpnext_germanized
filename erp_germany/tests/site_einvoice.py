"""The seller's legal data in real e-invoices, checked on a site at the end of the site test.

eu_einvoice generates an e-invoice of a complete standard-rated invoice in every profile it offers, and its Schematron
check of the business rules (EN 16931, XRechnung, Factur-X BASIC and EXTENDED) must report no failed rule, first
without the seller's legal data (the baseline), then with them: registered office, register entry, the Steuernummer in
ERPNext's field tax_id and the VAT ID as a row of the tax registrations. Each XML with the data carries BT-30, BT-31
and BT-32 and, in the profiles that have it, BT-33. An intra-community supply (category K) and a reverse-charge invoice
(AE) carry the seller's VAT ID, an invoice with a line not subject to VAT (O) carries none, and none of the three
fails a business rule, least of all BR-IC-02, BR-AE-02 or BR-O-02; the intra-community supply goes to an address in
another member state (BR-IC-12).

The invoices are built from the masters of eu_einvoice's test scaffold on the records ERPNext's setup creates (groups,
units, warehouse types), a fiscal year, a tax account, contacts, addresses with postal codes, a buyer reference, a
bank account behind the mode of payment and the seller's number at the buyer (BT-29), without which the baseline would
break BR-CO-26 for want of any seller identifier; ERPNext's own test records, which eu_einvoice's helper would build first,
need an empty test site."""

from xml.etree import ElementTree

import frappe

from erp_germany import einvoice_seller
from erp_germany import identity_fields as fields

RAM = "{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"
TAX_NUMBER = "97/815/08154"
VAT_ID = "DE136695976"
BUYER_VAT_ID = "ATU12345678"
IDENTITY = {
	"tax_id": TAX_NUMBER,
	"registered_office": "Musterstadt",
	"register_type": "HRB",
	"register_number": "12345",
	"tax_registrations": [
		{
			"kind": fields.TAX_NUMBER,
			"scope": "VAT",
			"state": "Berlin",
			"number": TAX_NUMBER,
			"valid_from": "2020-01-01",
		},
		{"kind": fields.VAT_ID, "number": VAT_ID, "valid_from": "2020-01-01"},
	],
}
INVOICE_DATE = "2026-07-01"
DUE_DATE = "2026-07-15"
EMPTY = {
	"tax_id": TAX_NUMBER,
	"registered_office": "",
	"register_type": "",
	"register_number": "",
	"tax_registrations": [],
}
PREFIX = "ERP-Germany E-Invoice"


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


def ensure(doctype: str, name: str, values: dict) -> str:
	if not frappe.db.exists(doctype, name):
		frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)
	return name


def map_code(retriever, code: str, doctype: str, name: str) -> None:
	"""Map a record to a code of the first code list of an eu_einvoice retriever, as eu_einvoice's own tests do."""
	code_list = retriever.code_lists[0]
	if not frappe.db.exists("Code List", code_list):
		frappe.get_doc(doctype="Code List", __newname=code_list, title=code_list).insert(
			ignore_permissions=True
		)
	linked = frappe.get_all(
		"Common Code",
		filters=[
			["code_list", "=", code_list],
			["Dynamic Link", "link_doctype", "=", doctype],
			["Dynamic Link", "link_name", "=", name],
		],
	)
	if not linked:
		frappe.get_doc(
			doctype="Common Code",
			code_list=code_list,
			title=code,
			common_code=code,
			applies_to=[{"link_doctype": doctype, "link_name": name}],
		).insert(ignore_permissions=True)
	frappe.local.request_cache.clear()


def contact(first: str, last: str, email: str, phone: str, link_doctype: str, link_name: str) -> str:
	found = frappe.db.get_value("Contact", {"email_id": email})
	if found:
		return found
	return (
		frappe.get_doc(
			{
				"doctype": "Contact",
				"first_name": first,
				"last_name": last,
				"email_ids": [{"email_id": email, "is_primary": 1}],
				"phone_nos": [{"phone": phone, "is_primary_phone": 1}],
				"links": [{"link_doctype": link_doctype, "link_name": link_name}],
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def masters() -> dict:
	"""Everything the complete invoices need beyond eu_einvoice's scaffold."""
	from erpnext.setup.setup_wizard.operations import install_fixtures
	from eu_einvoice.european_e_invoice.einvoice import duty_tax_fee_category_codes, payment_means_codes
	from eu_einvoice.tests import scaffold

	frappe.set_user("Administrator")
	install_fixtures.install(country="Germany")
	ensure_fiscal_year(INVOICE_DATE)
	company = scaffold.ensure_embed_test_company()
	scaffold.ensure_embed_test_customer()
	scaffold.ensure_embed_test_item()
	scaffold.ensure_embed_test_addresses()
	abbr = frappe.db.get_value("Company", company, "abbr")
	currency = frappe.db.get_value("Company", company, "default_currency")
	frappe.db.set_value(
		"Company", company, {"email": "rechnung@verkaeufer.example", "phone_no": "+49 30 1234567"}
	)
	seller_address, buyer_address = (
		scaffold.embed_test_company_address(),
		scaffold.embed_test_customer_address(),
	)
	frappe.db.set_value(
		"Address",
		seller_address,
		{"pincode": "10115", "city": "Berlin", "email_id": "rechnung@verkaeufer.example"},
	)
	frappe.db.set_value(
		"Address", buyer_address, {"pincode": "20095", "city": "Hamburg", "email_id": "einkauf@kunde.example"}
	)
	price_list = ensure(
		"Price List",
		f"{PREFIX} Selling",
		{"price_list_name": f"{PREFIX} Selling", "selling": 1, "currency": currency},
	)
	taxes = frappe.db.get_value(
		"Account", {"company": company, "account_name": "Duties and Taxes", "is_group": 1}
	)
	vat_account = ensure(
		"Account",
		f"{PREFIX} VAT 19 - {abbr}",
		{
			"account_name": f"{PREFIX} VAT 19",
			"parent_account": taxes,
			"company": company,
			"account_type": "Tax",
			"tax_rate": 19,
		},
	)
	banks = frappe.db.get_value(
		"Account", {"company": company, "account_type": "Bank", "is_group": 1}
	) or frappe.db.get_value("Account", {"company": company, "account_name": "Bank Accounts", "is_group": 1})
	bank_ledger = ensure(
		"Account",
		f"{PREFIX} Bank - {abbr}",
		{
			"account_name": f"{PREFIX} Bank",
			"parent_account": banks,
			"company": company,
			"account_type": "Bank",
		},
	)
	bank = ensure("Bank", f"{PREFIX} Bank", {"bank_name": f"{PREFIX} Bank", "swift_number": "COBADEFFXXX"})
	if not frappe.db.exists("Bank Account", {"account": bank_ledger, "company": company}):
		frappe.get_doc(
			{
				"doctype": "Bank Account",
				"account_name": f"{PREFIX} Giro",
				"bank": bank,
				"account": bank_ledger,
				"company": company,
				"is_company_account": 1,
				"iban": "DE02120300000000202051",
			}
		).insert(ignore_permissions=True)
	mode = ensure(
		"Mode of Payment",
		f"{PREFIX} Transfer",
		{
			"mode_of_payment": f"{PREFIX} Transfer",
			"type": "Bank",
			"accounts": [{"company": company, "default_account": bank_ledger}],
		},
	)
	map_code(payment_means_codes, "58", "Mode of Payment", mode)
	customer = frappe.get_doc("Customer", scaffold.CUSTOMER_NAME)
	if not any(row.company == company for row in customer.get("supplier_numbers") or []):
		customer.append("supplier_numbers", {"company": company, "supplier_number": "L-4711"})
		customer.save(ignore_permissions=True)
	abroad = f"{PREFIX} Lieferadresse Wien"
	if not frappe.db.exists("Address", {"address_title": abroad}):
		frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": abroad,
				"address_type": "Shipping",
				"address_line1": "Musterweg 1",
				"pincode": "1010",
				"city": "Wien",
				"country": "Austria",
				"links": [{"link_doctype": "Customer", "link_name": scaffold.CUSTOMER_NAME}],
			}
		).insert(ignore_permissions=True)
	categories = {}
	for code in ("K", "AE", "O"):
		name = ensure("Tax Category", f"{PREFIX} {code}", {"title": f"{PREFIX} {code}"})
		map_code(duty_tax_fee_category_codes, code, "Tax Category", name)
		categories[code] = name
	return {
		"company": company,
		"currency": currency,
		"price_list": price_list,
		"vat_account": vat_account,
		"mode": mode,
		"categories": categories,
		"seller_address": seller_address,
		"buyer_address": buyer_address,
		"abroad": frappe.db.get_value("Address", {"address_title": abroad}),
		"seller_contact": contact(
			"Erika", "Rechnung", "rechnung@verkaeufer.example", "+49 30 1234567", "Company", company
		),
		"buyer_contact": contact(
			"Max", "Einkauf", "einkauf@kunde.example", "+49 40 7654321", "Customer", scaffold.CUSTOMER_NAME
		),
	}


def complete_invoice(setup: dict, category: str | None = None):
	"""A draft Sales Invoice with what the business rules ask for: a standard-rated invoice with 19 % VAT, or one of
	the given VAT category without a tax row."""
	from eu_einvoice.tests import scaffold

	company, currency = setup["company"], setup["currency"]
	invoice = frappe.new_doc("Sales Invoice")
	invoice.update(
		{
			"company": company,
			"customer": scaffold.CUSTOMER_NAME,
			"company_address": setup["seller_address"],
			"customer_address": setup["buyer_address"],
			"company_contact_person": setup["seller_contact"],
			"contact_person": setup["buyer_contact"],
			"contact_email": "einkauf@kunde.example",
			"set_posting_time": 1,
			"posting_date": INVOICE_DATE,
			"due_date": DUE_DATE,
			"currency": currency,
			"debit_to": frappe.get_cached_value("Company", company, "default_receivable_account"),
			"selling_price_list": setup["price_list"],
			"price_list_currency": currency,
			"plc_conversion_rate": 1,
			"conversion_rate": 1,
			"einvoice_profile": "EN 16931",
			"buyer_reference": "04011000-12345-03",
			"terms": "Zahlbar innerhalb von 14 Tagen ohne Abzug.",
			"tax_category": setup["categories"].get(category) if category else None,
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
	if category is None:
		invoice.append(
			"taxes",
			{
				"charge_type": "On Net Total",
				"account_head": setup["vat_account"],
				"description": "Umsatzsteuer 19 %",
				"rate": 19,
			},
		)
	if category == "K":
		invoice.shipping_address_name = setup["abroad"]
	invoice.flags.ignore_permissions = True
	invoice.insert()
	for row in invoice.payment_schedule:
		row.mode_of_payment = setup["mode"]
	invoice.company_tax_id = TAX_NUMBER
	if category in ("K", "AE"):
		invoice.tax_id = BUYER_VAT_ID
	return invoice


def schematron_errors(xml: bytes, profile: str) -> list[str]:
	"""The failed business rules of eu_einvoice's Schematron check for the profile; warnings left out."""
	from eu_einvoice.schematron import get_validation_errors
	from eu_einvoice.utils import EInvoiceProfile

	errors, _warnings = get_validation_errors(xml.decode("utf-8"), EInvoiceProfile(profile))
	return errors


RSM = "{urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100}"
# Without one element, the stylesheet of each profile must report the rule that asks for it; a check that reports
# nothing at all, such as a stylesheet that silently fails, cannot pass for a clean invoice then.
BROKEN = {
	"BASIC": (f".//{RAM}SellerTradeParty", f"{RAM}Name", "[BR-06]"),
	"EN 16931": (f".//{RAM}SellerTradeParty", f"{RAM}Name", "[BR-06]"),
	"EXTENDED": (f".//{RAM}SellerTradeParty", f"{RAM}Name", "[BR-06]"),
	"XRECHNUNG": (f".//{RAM}ApplicableHeaderTradeAgreement", f"{RAM}BuyerReference", "[BR-DE-15]"),
}


def check_negative_controls(invoice) -> dict:
	"""The Schematron check fails a known rule when the invoice lacks what the rule asks for."""
	found = {}
	for profile, (parent_path, child, rule) in BROKEN.items():
		root = ElementTree.fromstring(generate(invoice, profile))  # noqa: S314 -- the XML eu_einvoice just generated
		parent = root.find(parent_path)
		removed = parent.find(child)
		expect(removed is not None, f"the {profile} XML has no {child} to remove")
		parent.remove(removed)
		for prefix, uri in (("rsm", RSM[1:-1]), ("ram", RAM[1:-1])):
			ElementTree.register_namespace(prefix, uri)
		errors = schematron_errors(
			ElementTree.tostring(root, encoding="utf-8", xml_declaration=True), profile
		)
		expect(
			any(error.startswith(rule) for error in errors),
			f"{profile} without {child} does not fail {rule}: {errors}",
		)
		found[profile] = rule
	return found


def check_category(setup: dict, category: str, rule: str, vat_id_expected: bool) -> dict:
	"""An invoice of the VAT category: the seller's VAT ID is there as the category asks, and no business rule fails,
	least of all the one about it; an intra-community supply goes to an address in another member state (BR-IC-12)."""
	invoice = complete_invoice(setup, category)
	xml = generate(invoice, "EN 16931")
	seller = seller_of(xml)
	vat_ids = [value for scheme, value in seller["schemes"] if scheme == "VA"]
	expect(
		vat_ids == ([VAT_ID] if vat_id_expected else []),
		f"a category {category} invoice carries the seller's VAT IDs {vat_ids}",
	)
	errors = schematron_errors(xml, "EN 16931")
	broken = [error for error in errors if rule in error]
	expect(not broken, f"a category {category} invoice breaks {rule}: {broken}")
	expect(not errors, f"a category {category} invoice fails business rules: {errors}")
	return {"schemes": seller["schemes"], "failed rules": 0}


def run() -> dict:
	from eu_einvoice.utils import EInvoiceProfile

	frappe.local.lang = "en"
	setup = masters()
	company = setup["company"]
	set_identity(company, EMPTY)
	invoice = complete_invoice(setup)
	baseline = {}
	for profile in (member.value for member in EInvoiceProfile):
		baseline[profile] = schematron_errors(generate(invoice, profile), profile)
	expect(
		not any(baseline.values()),
		f"the complete invoice fails business rules without the seller's legal data: {baseline}",
	)
	negative = check_negative_controls(invoice)
	set_identity(company, IDENTITY)
	results: dict = {}
	for profile in (member.value for member in EInvoiceProfile):
		xml = generate(invoice, profile)
		seller = seller_of(xml)
		allowed = einvoice_seller.PROFILES[profile]
		expect(("FC", TAX_NUMBER) in seller["schemes"], f"{profile} lacks BT-32: {seller}")
		expect(("VA", VAT_ID) in seller["schemes"], f"{profile} lacks BT-31: {seller}")
		expect(seller["registration"] == "HRB 12345", f"{profile} lacks BT-30: {seller}")
		if "description" in allowed:
			expect(
				(seller["description"] or "").startswith("Sitz: Musterstadt"),
				f"{profile} lacks BT-33: {seller}",
			)
		else:
			expect(not seller["description"], f"{profile} carries BT-33, which its schema lacks: {seller}")
		failed = schematron_errors(xml, profile)
		expect(not failed, f"{profile} fails business rules with the seller's legal data: {failed}")
		results[profile] = "valid, no failed business rule"
	results["negative controls"] = negative
	results["K"] = check_category(setup, "K", "BR-IC-02", vat_id_expected=True)
	results["AE"] = check_category(setup, "AE", "BR-AE-02", vat_id_expected=True)
	results["O"] = check_category(setup, "O", "BR-O-02", vat_id_expected=False)
	frappe.db.rollback()
	return results
