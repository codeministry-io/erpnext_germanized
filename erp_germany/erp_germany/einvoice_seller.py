"""The seller's legal data in an e-invoice, from the particulars of legal_block: the Steuernummer as the seller's tax
registration identifier (BT-32, scheme FC), the register entry as its legal registration identifier (BT-30) and the
remaining particulars as its additional legal information (BT-33).

eu_einvoice builds the e-invoice as a document of the library drafthorse and hands it to the hook
after_einvoice_generation before writing the XML; this module works on that document by its fields and imports
neither eu_einvoice nor drafthorse. The VAT ID (BT-31) stays as eu_einvoice writes it from ERPNext's field tax_id; EN
16931 allows BT-32 next to it. The ISO 6523 code list has no scheme for the German commercial register, so BT-30 carries
the register type and number without a scheme identifier, and the register court goes into BT-33."""

from dataclasses import dataclass

TAX_NUMBER_SCHEME = "FC"
# The profiles eu_einvoice offers and the seller's fields their schemas have: BT-30 and BT-32 from BASIC up, BT-33
# (ram:Description of the seller) from EN 16931 up. A profile not named here gets nothing.
PROFILES = {
	"BASIC": {"tax_number", "registration_id"},
	"EN 16931": {"tax_number", "registration_id", "description"},
	"XRECHNUNG": {"tax_number", "registration_id", "description"},
	"EXTENDED": {"tax_number", "registration_id", "description"},
}


@dataclass(frozen=True)
class SellerLegal:
	tax_number: str
	registration_id: str
	description: str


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
	)


def write(einvoice, legal: SellerLegal, profile: str | None = "EN 16931") -> None:
	"""Write the seller's legal data into a drafthorse document, only the fields the schema of the profile has. A
	Steuernummer is added unless the seller already has one (eu_einvoice writes ERPNext's tax_id as FC when it holds
	no VAT ID); empty values leave the XML as it was."""
	allowed = PROFILES.get(profile or "", set())
	seller = einvoice.trade.agreement.seller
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
