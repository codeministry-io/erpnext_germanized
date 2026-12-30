"""The seller's legal data in the e-invoice of a Sales Invoice (erp_germany.einvoice_seller), written in the hook
after_einvoice_generation that eu_einvoice calls with its drafthorse document. Without eu_einvoice nothing calls it."""

from erp_germany import einvoice_seller, identity


def write_seller(doc, method=None, einvoice=None) -> None:
	"""doc_events: Sales Invoice after_einvoice_generation, with the particulars of the company on the posting date in
	the language of the invoice, for the e-invoice profile of the invoice."""
	if einvoice is None or not doc.get("company") or not doc.get("posting_date"):
		return
	block = identity.legal_block(doc.company, doc.posting_date, lang=doc.get("language") or "de")
	einvoice_seller.write(einvoice, einvoice_seller.seller_legal(block), doc.get("einvoice_profile"))
