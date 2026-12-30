"""The seller's legal data in the e-invoice of a Sales Invoice (erp_germany.einvoice_seller), written in the hook
after_einvoice_generation that eu_einvoice calls with its drafthorse document. Without eu_einvoice nothing calls it."""

import frappe

from erp_germany import einvoice_seller, identity


def not_subject_to_vat(doc) -> bool | None:
	"""Whether the invoice has a line not subject to VAT (category O), by eu_einvoice's own test, which also makes it
	leave out the seller's VAT ID (BR-O-02); None where that test cannot be made, such as with another version of
	eu_einvoice. The generator is looked up at call time, so this app never imports eu_einvoice at module level."""
	try:
		from eu_einvoice.european_e_invoice.einvoice import get_generator_class
		from eu_einvoice.utils import EInvoiceProfile

		generator = get_generator_class(doc.doctype)(doc, EInvoiceProfile(doc.get("einvoice_profile")))
		return bool(generator._has_not_subject_to_vat_line())
	except Exception:
		frappe.log_error(title="ERP-Germany: the VAT category of an e-invoice could not be read")
		return None


def write_seller(doc, method=None, einvoice=None) -> None:
	"""doc_events: Sales Invoice after_einvoice_generation, with the particulars of the company on the posting date in
	the language of the invoice, for the e-invoice profile of the invoice. The seller's VAT ID is added where
	eu_einvoice wrote none, unless the invoice has a line not subject to VAT or that cannot be told."""
	if einvoice is None or not doc.get("company") or not doc.get("posting_date"):
		return
	block = identity.legal_block(doc.company, doc.posting_date, lang=doc.get("language") or "de")
	einvoice_seller.write(
		einvoice,
		einvoice_seller.seller_legal(block),
		doc.get("einvoice_profile"),
		may_add_vat_id=not_subject_to_vat(doc) is False,
		vat_id_decided=identity.vat_id_by_registrations(doc.company),
	)
