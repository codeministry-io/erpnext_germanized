"""The fields the app adds to ERPNext's Company for the legal and tax identity of a company, as Frappe's
create_custom_fields takes them, and the options of their selects. The labels are English; the German texts come from
translations/de.csv."""

from erp_germany.terms import Term

MODULE = "ERP-Germany"
COMPANY = "Company"
# The register fields of erpnext_germany, used as they are where that app is installed.
REGISTER_FIELDS = ("register_type", "register_number", "register_court")
REGISTER_TYPES = ("HRA", "HRB", "GnR", "GsR", "PR", "VR")
# The Gesellschaftsregister of the eingetragene GbR, which erpnext_germany's list of register types lacks.
SOCIETY_REGISTER = "GsR"

LEGAL_FORMS = (
	"Einzelunternehmen",
	"e.K.",
	"GbR",
	"eGbR",
	"OHG",
	"KG",
	"GmbH & Co. KG",
	"UG (haftungsbeschränkt) & Co. KG",
	"AG & Co. KG",
	"SE & Co. KG",
	"GmbH",
	"gGmbH",
	"UG (haftungsbeschränkt)",
	"AG",
	"SE",
	"KGaA",
	"GmbH & Co. KGaA",
	"eG",
	"e.V.",
	"VVaG",
	"PartG",
	"PartG mbB",
	"Stiftung",
	"Other",
)
OTHER_FORM = "Other"
# Legal forms whose capital is Grundkapital rather than Stammkapital.
STOCK_CORPORATIONS = ("AG", "SE", "KGaA", "GmbH & Co. KGaA")
NATURAL_PERSON = "Natural Person"
FIRM = "Company"
OFFICER_KINDS = (NATURAL_PERSON, FIRM)
# Tables and child fields that hold personal or tax data, readable and writable on permission level 1 only, which the
# app gives to these roles.
PRIVATE_LEVEL = 1
PRIVATE_ROLES = ("Accounts Manager", "System Manager")
PRIVATE_TABLES = ("shareholders", "establishments", "tax_registrations")
PRIVATE_OFFICER_FIELDS = ("is_shareholder",)
# The marker of a row whose first day an app derived when it took values over; a person confirms it by unticking it.
FIRST_DAY_DERIVED = "first_day_derived"
# The field that holds the first day of a row of each table.
FIRST_DAY = {
	"officers": "from_date",
	"shareholders": "from_date",
	"establishments": "from_date",
	"tax_registrations": "valid_from",
	"tax_regimes": "from_date",
}

MANAGING_DIRECTOR = "Managing Director"
BOARD_CHAIR = "Executive Board Chair"
BOARD_MEMBER = "Executive Board Member"
SUPERVISORY_CHAIR = "Supervisory Board Chair"
SUPERVISORY_MEMBER = "Supervisory Board Member"
AUTHORISED_OFFICER = "Authorised Officer"
LIQUIDATOR = "Liquidator"
LIABLE_PARTNER = "Personally Liable Partner"
OWNER = "Owner"
OFFICER_ROLES = (
	MANAGING_DIRECTOR,
	BOARD_CHAIR,
	BOARD_MEMBER,
	SUPERVISORY_CHAIR,
	SUPERVISORY_MEMBER,
	AUTHORISED_OFFICER,
	LIQUIDATOR,
	LIABLE_PARTNER,
	OWNER,
)
REPRESENTATION = ("Sole Representation", "Joint Representation", "No Representation")
SHAREHOLDER_KINDS = ("Natural Person", "Corporation", "Business Partnership")

TAX_NUMBER = "Tax Number"
ECONOMIC_ID = "Economic ID"
FOREIGN_VAT_ID = "Foreign VAT ID"
VAT_ID = "VAT ID"
REGISTRATION_KINDS = (TAX_NUMBER, VAT_ID, ECONOMIC_ID, FOREIGN_VAT_ID)
ALL_TAXES = "All Taxes"
TAX_SCOPES = (ALL_TAXES, "VAT", "Income and Trade Taxes", "Wage Tax")
AGREED = "Agreed Consideration"
RECEIVED = "Received Consideration"
VAT_TAXATION = (AGREED, RECEIVED)

# The child tables on Company: field name, DocType and label.
TABLES = {
	"officers": ("Company Officer", Term("Managing Directors and Boards")),
	"shareholders": ("Company Shareholder", Term("Shareholders")),
	"establishments": ("Company Establishment", Term("Establishments")),
	"tax_registrations": ("Company Tax Registration", Term("Tax Registrations")),
	"tax_regimes": ("Company Tax Regime", Term("Tax Regime")),
}

# The fields of each child table that the functions hand out.
ROW_FIELDS = {
	"officers": (
		"officer_name",
		"officer_kind",
		"role",
		"officer_title",
		"representation",
		"is_shareholder",
		"signs_annual_accounts",
		"firm_registered_office",
		"firm_register_type",
		"firm_register_number",
		"firm_register_court",
		"firm_managing_directors",
		"from_date",
		"to_date",
		"first_day_derived",
	),
	"shareholders": (
		"shareholder_name",
		"kind",
		"percent",
		"nominal_amount",
		"street",
		"postal_code",
		"town",
		"country",
		"tax_number_state",
		"tax_number",
		"tax_id_number",
		"economic_id",
		"foreign_tax_id",
		"from_date",
		"to_date",
		"first_day_derived",
	),
	"establishments": (
		"establishment_name",
		"municipality",
		"postal_code",
		"municipality_key",
		"trade_tax_number",
		"address",
		"from_date",
		"to_date",
		"first_day_derived",
	),
	"tax_registrations": (
		"kind",
		"scope",
		"state",
		"number",
		"elster_number",
		"tax_office",
		"tax_office_number",
		"country",
		"valid_from",
		"valid_to",
		"first_day_derived",
	),
	"tax_regimes": (
		"small_business",
		"vat_taxation",
		"permanent_extension",
		"from_date",
		"to_date",
		"first_day_derived",
	),
}
# The Company form ends its first tab with hidden fields of the tree; the new tab follows them.
TAB_AFTER = "old_parent"


def options(values) -> str:
	return "\n".join(values)


def register_fields(insert_after: str) -> list[dict]:
	"""Fields of the same names as erpnext_germany's register fields, for a site without that app; the register court
	is free text, because the list of courts belongs to erpnext_germany."""
	return [
		{
			"fieldname": "register_type",
			"label": "Register Type",
			"fieldtype": "Select",
			"options": options(("", *REGISTER_TYPES)),
			"insert_after": insert_after,
			"translatable": 0,
			"module": MODULE,
		},
		{
			"fieldname": "register_number",
			"label": "Register Number",
			"fieldtype": "Data",
			"insert_after": "register_type",
			"description": "The number without the register type, such as 12345",
			"translatable": 0,
			"module": MODULE,
		},
		{
			"fieldname": "register_court",
			"label": "Register Court",
			"fieldtype": "Data",
			"insert_after": "register_number",
			"description": "The local court that keeps the register, such as Amtsgericht Musterstadt",
			"translatable": 0,
			"module": MODULE,
		},
	]


# The address for tax returns, which ELSTER takes in these parts.
FILING_ADDRESS = (
	("filing_street", "Street", "Data"),
	("filing_house_number", "House Number", "Data"),
	("filing_house_number_suffix", "House Number Suffix", "Data"),
	("filing_address_supplement", "Address Supplement", "Data"),
	("filing_postal_code", "Postal Code", "Data"),
	("filing_town", "Town", "Data"),
	("filing_country", "Country", "Link"),
)


def filing_address_fields(insert_after: str) -> list[dict]:
	fields = [
		{
			"fieldname": "filing_address_section",
			"label": "Address for Tax Returns",
			"fieldtype": "Section Break",
			"insert_after": insert_after,
			"description": "The address of the company in the parts tax returns ask for",
		}
	]
	after = "filing_address_section"
	for number, (fieldname, label, fieldtype) in enumerate(FILING_ADDRESS):
		field = {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, "insert_after": after}
		if fieldtype == "Link":
			field["options"] = "Country"
		fields.append(field)
		after = fieldname
		if number == 3:
			fields.append(
				{"fieldname": "filing_address_column", "fieldtype": "Column Break", "insert_after": after}
			)
			after = "filing_address_column"
	return fields


def _table(fieldname: str, after: str) -> list[dict]:
	doctype, label = TABLES[fieldname]
	return [
		{
			"fieldname": f"{fieldname}_section",
			"label": label,
			"fieldtype": "Section Break",
			"insert_after": after,
			"collapsible": 0,
		},
		{
			"fieldname": fieldname,
			"label": label,
			"fieldtype": "Table",
			"options": doctype,
			"insert_after": f"{fieldname}_section",
		},
	]


def identity_fields(with_register: bool) -> list[dict]:
	"""The fields on Company in their order; with_register adds the register fields, for a site without
	erpnext_germany."""
	fields = [
		{
			"fieldname": "legal_tax_tab",
			"label": "Legal and Tax",
			"fieldtype": "Tab Break",
			"insert_after": TAB_AFTER,
		},
		{
			"fieldname": "legal_identity_section",
			"label": "Legal Identity",
			"fieldtype": "Section Break",
			"insert_after": "legal_tax_tab",
		},
		{
			"fieldname": "legal_form",
			"label": "Legal Form",
			"fieldtype": "Select",
			"options": options(("", *LEGAL_FORMS)),
			"insert_after": "legal_identity_section",
			"translatable": 0,
		},
		{
			"fieldname": "legal_form_other",
			"label": "Other Legal Form",
			"fieldtype": "Data",
			"insert_after": "legal_form",
			"depends_on": f"eval:doc.legal_form=='{OTHER_FORM}'",
			"mandatory_depends_on": f"eval:doc.legal_form=='{OTHER_FORM}'",
			"description": "The legal form as registered, such as a foreign form",
		},
		{
			"fieldname": "registered_office",
			"label": "Registered Office",
			"fieldtype": "Data",
			"insert_after": "legal_form_other",
			"description": "The town named as the seat in the articles of association, such as Musterstadt",
		},
		{
			"fieldname": "place_of_management",
			"label": "Place of Management",
			"fieldtype": "Data",
			"insert_after": "registered_office",
			"description": "Only where the business is managed elsewhere than at the registered office (section 10 AO)",
		},
		{
			"fieldname": "legal_identity_column",
			"fieldtype": "Column Break",
			"insert_after": "place_of_management",
		},
		{
			"fieldname": "share_capital",
			"label": "Share Capital",
			"fieldtype": "Currency",
			"options": "default_currency",
			"insert_after": "legal_identity_column",
			"description": "Stammkapital or Grundkapital as registered",
		},
		{
			"fieldname": "outstanding_contributions",
			"label": "Outstanding Contributions",
			"fieldtype": "Currency",
			"options": "default_currency",
			"insert_after": "share_capital",
			"description": "Cash contributions not yet paid in; business letters that state the capital must also state this",
		},
		{
			"fieldname": "business_purpose",
			"label": "Business Purpose",
			"fieldtype": "Small Text",
			"insert_after": "outstanding_contributions",
			"description": "The object of the company as in the articles of association",
		},
	]
	after = "business_purpose"
	fields += filing_address_fields(after)
	after = FILING_ADDRESS[-1][0]
	if with_register:
		fields += register_fields(after)
		after = REGISTER_FIELDS[-1]
	for fieldname in TABLES:
		fields += _table(fieldname, after)
		after = fieldname
	for field in fields:
		if (
			field["fieldname"] in PRIVATE_TABLES
			or field["fieldname"].removesuffix("_section") in PRIVATE_TABLES
		):
			field["permlevel"] = PRIVATE_LEVEL
	for field in fields:
		field["module"] = MODULE
	return fields


def own_fieldnames(with_register: bool) -> list[str]:
	return [field["fieldname"] for field in identity_fields(with_register)]
