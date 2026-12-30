"""The seller's legal data in an e-invoice, from the particulars of legal_block: the Steuernummer as the seller's tax
registration identifier (BT-32, scheme FC), the register entry as its legal registration identifier (BT-30) and the
remaining particulars as its additional legal information (BT-33).

eu_einvoice builds the e-invoice as a document of the library drafthorse and hands it to the hook
after_einvoice_generation before writing the XML; this module works on that document by its fields and imports
neither eu_einvoice nor drafthorse. eu_einvoice writes the VAT ID (BT-31) from ERPNext's field tax_id; where the
company names its VAT ID in the tax registrations, that one replaces it, as legal_block prints it. EN
16931 allows BT-32 next to it. The ISO 6523 code list has no scheme for the German commercial register, so BT-30 carries
the register type and number without a scheme identifier, and the register court goes into BT-33."""

from dataclasses import dataclass

TAX_NUMBER_SCHEME = "FC"
VAT_ID_SCHEME = "VA"
# The profiles eu_einvoice offers and the seller's fields their schemas have: BT-30, BT-31 and BT-32 from BASIC up,
# BT-33 (ram:Description of the seller) from EN 16931 up. A profile not named here gets nothing.
PROFILES = {
	"BASIC": {"vat_id", "tax_number", "registration_id"},
	"EN 16931": {"vat_id", "tax_number", "registration_id", "description"},
	"XRECHNUNG": {"vat_id", "tax_number", "registration_id", "description"},
	"EXTENDED": {"vat_id", "tax_number", "registration_id", "description"},
}


@dataclass(frozen=True)
class SellerLegal:
	tax_number: str
	registration_id: str
	description: str
	vat_id: str = ""


def seller_legal(block: dict) -> SellerLegal:
	"""What the e-invoice carries of the particulars: lines without the name, VAT ID and Steuernummer, which have fields
	of their own, joined into one text."""
	skip = {block.get("company_name") or ""}
	lines = [line for line in block.get("lines") or [] if line not in skip]
	lines = [
		line
		for line in lines
		if not (block.get("vat_id") and line.endswith(block["vat_id"]))
		and not (block.get("tax_number") and line.endswith(block["tax_number"]))
	]
	return SellerLegal(
		tax_number=block.get("tax_number") or "",
		registration_id=block.get("register") or "",
		description="; ".join(lines),
		vat_id=block.get("vat_id") or "",
	)


def write(einvoice, legal: SellerLegal, profile: str | None = "EN 16931") -> None:
	"""Write the seller's legal data into a drafthorse document, only the fields the schema of the profile has. A
	Steuernummer is added unless the seller already has one (eu_einvoice writes ERPNext's tax_id as FC when it holds
	no VAT ID); empty values leave the XML as it was."""
	allowed = PROFILES.get(profile or "", set())
	seller = einvoice.trade.agreement.seller
	if legal.vat_id and "vat_id" in allowed:
		registrations = seller.tax_registrations
		found = [
			item for item in registrations.children if getattr(item.id, "_scheme_id", "") == VAT_ID_SCHEME
		]
		item = found[0] if found else registrations.empty_element()
		item.id = (VAT_ID_SCHEME, legal.vat_id)
		if not found:
			registrations.add(item)
	if legal.tax_number and "tax_number" in allowed:
		registrations = seller.tax_registrations
		schemes = {getattr(item.id, "_scheme_id", "") for item in registrations.children}
		if TAX_NUMBER_SCHEME not in schemes:
			item = registrations.empty_element()
			item.id = (TAX_NUMBER_SCHEME, legal.tax_number)
			registrations.add(item)
	if legal.registration_id and "registration_id" in allowed:
		seller.legal_organization.id = legal.registration_id
	if legal.description and "description" in allowed:
		seller.description = legal.description
