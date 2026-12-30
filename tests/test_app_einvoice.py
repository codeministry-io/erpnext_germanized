"""The seller's legal data in an e-invoice, on a stand-in with the fields of drafthorse's document that the hook
writes; the site test writes them into a real drafthorse document and reads the XML."""

from types import SimpleNamespace

from erp_germany import einvoice_seller

BLOCK = {
	"company_name": "Muster GmbH",
	"register": "HRB 12345",
	"vat_id": "DE136695976",
	"tax_number": "97/815/08154",
	"lines": [
		"Muster GmbH",
		"Sitz: Musterstadt",
		"Registergericht: Amtsgericht Musterstadt, HRB 12345",
		"Geschäftsführer: Erika Mustermann",
		"USt-IdNr.: DE136695976",
		"Steuernummer: 97/815/08154",
	],
}


class Identifier:
	def __init__(self, scheme: str = "", text: str = ""):
		self._scheme_id, self._text = scheme, text


class Registration:
	"""Like drafthorse, setting the id to a pair of scheme and text makes an identifier of it."""

	def __init__(self, scheme: str = "", text: str = ""):
		self.id = Identifier(scheme, text)

	@property
	def id(self):
		return self._id

	@id.setter
	def id(self, value):
		self._id = Identifier(*value) if isinstance(value, tuple) else value


class Registrations:
	def __init__(self, *items):
		self.children = list(items)

	def empty_element(self):
		return Registration()

	def add(self, item):
		self.children.append(item)


def document(*registrations):
	seller = SimpleNamespace(
		tax_registrations=Registrations(*registrations),
		legal_organization=SimpleNamespace(id=None),
		description=None,
	)
	return SimpleNamespace(trade=SimpleNamespace(agreement=SimpleNamespace(seller=seller)))


class TestSellerLegal:
	def test_the_particulars_without_name_vat_id_and_tax_number(self):
		legal = einvoice_seller.seller_legal(BLOCK)
		assert legal == einvoice_seller.SellerLegal(
			tax_number="97/815/08154",
			registration_id="HRB 12345",
			description="Sitz: Musterstadt; Registergericht: Amtsgericht Musterstadt, HRB 12345; "
			"Geschäftsführer: Erika Mustermann",
			vat_id="DE136695976",
		)

	def test_an_empty_block(self):
		assert einvoice_seller.seller_legal({}) == einvoice_seller.SellerLegal("", "", "")


class TestWrite:
	def test_the_tax_number_next_to_the_vat_id_and_the_legal_data(self):
		einvoice = document(Registration("VA", "DE136695976"))
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK))
		seller = einvoice.trade.agreement.seller
		assert [(item.id._scheme_id, item.id._text) for item in seller.tax_registrations.children] == [
			("VA", "DE136695976"),
			("FC", "97/815/08154"),
		]
		assert seller.legal_organization.id == "HRB 12345"
		assert seller.description.startswith("Sitz: Musterstadt")

	def test_a_tax_number_eu_einvoice_wrote_stays_alone(self):
		einvoice = document(Registration("FC", "97/815/08154"))
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal({**BLOCK, "vat_id": ""}))
		assert len(einvoice.trade.agreement.seller.tax_registrations.children) == 1

	def test_the_vat_id_of_the_tax_registrations_replaces_the_one_from_tax_id(self):
		einvoice = document(Registration("VA", "DE999999995"))
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK))
		registrations = einvoice.trade.agreement.seller.tax_registrations.children
		assert [(item.id._scheme_id, item.id._text) for item in registrations] == [
			("VA", "DE136695976"),
			("FC", "97/815/08154"),
		]

	def test_a_vat_id_not_yet_granted_is_removed(self):
		einvoice = document(Registration("VA", "DE136695976"), Registration("FC", "97/815/08154"))
		einvoice_seller.write(
			einvoice, einvoice_seller.seller_legal({**BLOCK, "vat_id": ""}), vat_id_decided=True
		)
		registrations = einvoice.trade.agreement.seller.tax_registrations.children
		assert [(item.id._scheme_id, item.id._text) for item in registrations] == [("FC", "97/815/08154")]

	def test_without_vat_id_rows_the_vat_id_from_tax_id_stays(self):
		einvoice = document(Registration("VA", "DE136695976"))
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal({**BLOCK, "vat_id": ""}))
		registrations = einvoice.trade.agreement.seller.tax_registrations.children
		assert ("VA", "DE136695976") in [(item.id._scheme_id, item.id._text) for item in registrations]

	def test_a_vat_id_is_added_only_where_the_caller_allows_it(self):
		einvoice = document(Registration("FC", "97/815/08154"))
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK))
		registrations = einvoice.trade.agreement.seller.tax_registrations.children
		assert [(item.id._scheme_id, item.id._text) for item in registrations] == [("FC", "97/815/08154")]
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK), may_add_vat_id=True)
		assert [(item.id._scheme_id, item.id._text) for item in registrations] == [
			("FC", "97/815/08154"),
			("VA", "DE136695976"),
		]

	def test_nothing_to_write(self):
		einvoice = document()
		einvoice_seller.write(einvoice, einvoice_seller.SellerLegal("", "", ""))
		seller = einvoice.trade.agreement.seller
		assert (seller.tax_registrations.children, seller.legal_organization.id, seller.description) == (
			[],
			None,
			None,
		)


class TestProfiles:
	def test_basic_has_no_description(self):
		einvoice = document()
		einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK), "BASIC")
		seller = einvoice.trade.agreement.seller
		assert seller.description is None
		assert seller.legal_organization.id == "HRB 12345"
		assert len(seller.tax_registrations.children) == 1

	def test_the_profiles_with_a_description(self):
		for profile in ("EN 16931", "XRECHNUNG", "EXTENDED"):
			einvoice = document()
			einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK), profile)
			assert einvoice.trade.agreement.seller.description.startswith("Sitz")

	def test_an_unknown_profile_gets_nothing(self):
		for profile in ("MINIMUM", None):
			einvoice = document()
			einvoice_seller.write(einvoice, einvoice_seller.seller_legal(BLOCK), profile)
			seller = einvoice.trade.agreement.seller
			assert (seller.tax_registrations.children, seller.legal_organization.id, seller.description) == (
				[],
				None,
				None,
			)
