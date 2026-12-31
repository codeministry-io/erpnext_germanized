"""The legal and tax identity of a company, checked on a site: the fields and child tables on Company, the register
fields of erpnext_germany used as they are, the check before saving, the functions other apps call for two companies,
what a user who may read only level 0 of Company gets, that every standard rule of Company survives, and the seller's legal data in an e-invoice. It works on two
companies of its own, which it creates once and resets on every run; every date is fixed."""

import datetime

import frappe

from erp_germany import einvoice, identity
from erp_germany import identity_fields as fields
from erp_germany import identity_rules as rules

COMPANY = "Muster Identität GmbH"
ABBR = "MIG"
PARTNERSHIP = "Muster Identität GmbH & Co. KG"
PARTNERSHIP_ABBR = "MIK"


def expect(condition: object, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def make_company(name: str = COMPANY, abbr: str = ABBR) -> None:
	if frappe.db.exists("Company", name):
		return
	company = frappe.new_doc("Company")
	company.update({"company_name": name, "abbr": abbr, "default_currency": "EUR", "country": "Germany"})
	company.insert(ignore_permissions=True)


IDENTITY = {
	"tax_id": "DE136695976",
	"legal_form": "GmbH",
	"registered_office": "Musterstadt",
	"share_capital": 25000,
	"register_type": "HRB",
	"register_number": "12345",
	"register_court": "Berlin (Charlottenburg)",
	"filing_street": "Musterstraße",
	"filing_house_number": "1",
	"filing_house_number_suffix": "a",
	"filing_postal_code": "10115",
	"filing_town": "Berlin",
	"officers": [
		{
			"officer_name": "Erika Mustermann",
			"role": fields.MANAGING_DIRECTOR,
			"from_date": "2026-01-01",
			"to_date": "2026-06-30",
		},
		{
			"officer_name": "Max Mustermann",
			"role": fields.MANAGING_DIRECTOR,
			"officer_title": "Geschäftsführer und Sprecher",
			"from_date": "2026-07-01",
			"is_shareholder": 1,
		},
		{"officer_name": "Moritz Muster", "role": fields.SUPERVISORY_CHAIR, "from_date": "2026-01-01"},
	],
	"shareholders": [
		{
			"shareholder_name": "Muster Holding GmbH",
			"kind": "Corporation",
			"percent": 100,
			"from_date": "2026-01-01",
		},
	],
	"establishments": [
		{
			"municipality": "Berlin",
			"postal_code": "10115",
			"municipality_key": "11000000",
			"from_date": "2026-01-01",
		},
	],
	"tax_registrations": [
		{
			"kind": fields.TAX_NUMBER,
			"scope": "VAT",
			"state": "Berlin",
			"number": "97/815/08154",
			"valid_from": "2026-01-01",
		},
		{"kind": fields.TAX_NUMBER, "scope": "VAT", "number": "2293081508150", "valid_from": "2026-01-01"},
		{"kind": fields.ECONOMIC_ID, "number": "DE136695976-00001", "valid_from": "2026-01-01"},
		{"kind": fields.ECONOMIC_ID, "number": "DE136695976-00002", "valid_from": "2026-01-01"},
	],
	"tax_regimes": [
		{
			"from_date": "2026-01-01",
			"to_date": "2026-12-31",
			"small_business": 1,
			"vat_taxation": fields.AGREED,
		},
		{"from_date": "2027-01-01", "vat_taxation": fields.RECEIVED},
	],
}
PARTNERSHIP_IDENTITY = {
	"tax_id": "",
	"legal_form": "GmbH & Co. KG",
	"registered_office": "Beispielstadt",
	"register_type": "HRA",
	"register_number": "777",
	"register_court": "Köln",
	"officers": [
		{
			"officer_name": "Muster Verwaltungs GmbH",
			"officer_kind": fields.FIRM,
			"role": fields.LIABLE_PARTNER,
			"from_date": "2026-01-01",
			"firm_registered_office": "Beispielstadt",
			"firm_register_type": "HRB",
			"firm_register_number": "4711",
			"firm_register_court": "Köln",
			"firm_managing_directors": "Erika Mustermann",
		}
	],
	"tax_registrations": [
		{"kind": fields.TAX_NUMBER, "number": "1096081508187", "valid_from": "2026-01-01"},
	],
}


def reset(name: str, values: dict):
	company = frappe.get_doc("Company", name)
	for table in fields.TABLES:
		company.set(table, [])
	company.update(values)
	company.save(ignore_permissions=True)
	frappe.db.commit()
	company.reload()
	return company


def check_fields() -> list[str]:
	meta = frappe.get_meta("Company")
	missing = [name for name in fields.own_fieldnames(with_register=False) if not meta.has_field(name)]
	expect(missing == [], f"Company lacks the fields {missing}")
	for table, (doctype, _label) in fields.TABLES.items():
		expect(meta.get_field(table).options == doctype, f"Company.{table} is no table of {doctype}")
		expect(frappe.get_meta(doctype).istable, f"{doctype} is no child table")
		level = fields.PRIVATE_LEVEL if table in fields.PRIVATE_TABLES else 0
		expect(
			meta.get_field(table).permlevel == level,
			f"Company.{table} lies on level {meta.get_field(table).permlevel}",
		)
	expect(
		frappe.get_meta("Company Officer").get_field("is_shareholder").permlevel == fields.PRIVATE_LEVEL,
		"is_shareholder of an officer lies on level 0",
	)
	for role in fields.PRIVATE_ROLES:
		rule = frappe.db.get_value(
			"Custom DocPerm",
			{"parent": "Company", "role": role, "permlevel": fields.PRIVATE_LEVEL},
			["read", "write"],
			as_dict=True,
		)
		expect(rule and rule.read and rule.write, f"{role} may not read and write level 1 of Company: {rule}")
	register = frappe.get_all(
		"Custom Field",
		filters={"dt": "Company", "fieldname": ["in", fields.REGISTER_FIELDS]},
		fields=["fieldname", "fieldtype", "module"],
	)
	if "erpnext_germany" in frappe.get_installed_apps():
		expect(len(register) == 3, f"erpnext_germany's register fields are not on Company: {register}")
		expect(
			all(row.module != fields.MODULE for row in register),
			f"the register fields of erpnext_germany carry the module ERP-Germany: {register}",
		)
		expect(
			meta.get_field("register_court").fieldtype == "Select",
			"register_court is not erpnext_germany's select of the courts",
		)
		expect(
			fields.SOCIETY_REGISTER in (meta.get_field("register_type").options or "").split("\n"),
			"the register types lack GsR",
		)
	return sorted(fields.own_fieldnames(with_register=False))


def refused(company, change) -> str:
	"""The message of the check before saving when the change is applied; the change is undone."""
	before = company.as_dict()
	change(company)
	try:
		company.save(ignore_permissions=True)
	except frappe.ValidationError as error:
		return str(error)
	finally:
		frappe.db.rollback()
		company.reload()
	raise AssertionError(f"saving the company accepted a broken identity: {before.get('name')}")


def check_saving() -> dict:
	make_company()
	make_company(PARTNERSHIP, PARTNERSHIP_ABBR)
	company = reset(COMPANY, IDENTITY)
	elster = [(row.state, row.elster_number, row.tax_office_number) for row in company.tax_registrations][:2]
	expect(
		elster == [("Berlin", "1197081508154", "1197"), ("Hamburg", "2293081508150", "2293")],
		f"the Steuernummern got the ELSTER forms and states {elster}",
	)
	reset(PARTNERSHIP, PARTNERSHIP_IDENTITY)
	overlap = refused(
		company,
		lambda doc: doc.append(
			"officers",
			{"officer_name": "Max Mustermann", "role": fields.MANAGING_DIRECTOR, "from_date": "2026-12-01"},
		),
	)
	expect("overlap" in overlap, f"two terms of the same director at once were refused with: {overlap}")
	same_office = refused(
		company,
		lambda doc: doc.append(
			"tax_registrations",
			{
				"kind": fields.TAX_NUMBER,
				"scope": "VAT",
				"number": "2293081508150",
				"valid_from": "2026-06-01",
			},
		),
	)
	expect("overlap" in same_office, f"two Steuernummern of one office were refused with: {same_office}")
	wrong_vat = refused(company, lambda doc: doc.set("tax_id", "DE13669597"))
	expect("VAT ID" in wrong_vat, f"a wrong VAT ID was refused with: {wrong_vat}")
	wrong_number = refused(company, lambda doc: doc.tax_registrations[0].set("number", "9198081508152"))
	expect(
		"Steuernummer" in wrong_number, f"a Steuernummer of another state was refused with: {wrong_number}"
	)
	district = refused(company, lambda doc: doc.tax_registrations[0].set("number", "97/000/08154"))
	expect("district" in district, f"a forbidden district was refused with: {district}")
	wrong_digit = {"kind": fields.ECONOMIC_ID, "number": "DE136695975", "valid_from": "2026-01-01"}

	def overlap_and_hint(doc) -> None:
		doc.append(
			"officers",
			{"officer_name": "Max Mustermann", "role": fields.MANAGING_DIRECTOR, "from_date": "2026-12-01"},
		)
		doc.append("tax_registrations", wrong_digit)

	together = refused(company, overlap_and_hint)
	expect(
		"overlap" in together and "check digit" in together and "Please also check" in together,
		f"an overlap and a check digit were not reported together: {together}",
	)
	# The day in a message follows the date format of the user; the test site has none and would show the ISO form.
	frappe.local.user_date_format = "dd.mm.yyyy"
	try:
		shares = refused(
			company,
			lambda doc: doc.append(
				"shareholders",
				{
					"shareholder_name": "Zweite Holding",
					"kind": "Corporation",
					"percent": 30,
					"from_date": "2026-01-01",
				},
			),
		)
	finally:
		frappe.local.user_date_format = None
	expect(
		"01.01.2026" in shares and " 130 " in shares and "130.0" not in shares,
		f"the shares were refused without the day and number in the user's format: {shares}",
	)
	frappe.clear_messages()
	company.append("tax_registrations", wrong_digit)
	company.save(ignore_permissions=True)
	hint = frappe.local.message_log[-1] if frappe.local.message_log else ""
	expect(
		"The company is saved" in str(hint) and "Saved, please check" in str(hint) and "orange" in str(hint),
		f"a check digit that does not fit was not shown as a hint of a saved company: {hint}",
	)
	frappe.clear_messages()
	reset(COMPANY, IDENTITY)
	return {"elster": elster, "refused": 7, "shares": shares[:90]}


def check_functions() -> dict:
	directors = [row["officer_name"] for row in identity.managing_directors(COMPANY, "2026-06-30")]
	expect(directors == ["Erika Mustermann"], f"the management on 2026-06-30 is {directors}")
	directors = [
		row["officer_name"] for row in identity.officers(COMPANY, "2026-07-01", [fields.MANAGING_DIRECTOR])
	]
	expect(directors == ["Max Mustermann"], f"the managing directors on 2026-07-01 are {directors}")
	expect(
		identity.is_small_business(COMPANY, "2026-12-31") is True, "the company is no small business in 2026"
	)
	expect(
		identity.is_small_business(COMPANY, "2027-01-01") is False, "the company is a small business in 2027"
	)
	expect(identity.is_small_business(COMPANY, "2025-12-31") is None, "a day without a regime is not unknown")
	expect(
		identity.is_small_business(PARTNERSHIP, "2026-12-31") is None,
		"the partnership's regime is not unknown",
	)
	regime = identity.tax_regime(COMPANY, "2027-03-01")
	expect(regime["vat_taxation"] == fields.RECEIVED, f"the regime in 2027 is {regime}")
	regimes = identity.tax_regimes(COMPANY, "2025-12-01", "2027-01-31")
	expect(
		[(str(row["from_date"]), row["vat_taxation"], row["small_business"]) for row in regimes]
		== [("2026-01-01", fields.AGREED, True), ("2027-01-01", fields.RECEIVED, False)],
		f"the regimes from December 2025 to January 2027 are {regimes}",
	)
	expect(
		rules.regime_on(regimes, datetime.date(2025, 12, 31)) is None,
		"a day before the first regime is known",
	)
	expect(identity.tax_regimes(COMPANY, "2025-01-01", "2025-12-31") == [], "2025 has a regime")
	expect(
		identity.tax_regimes(PARTNERSHIP, "2026-01-01", "2026-12-31") == [], "the partnership has a regime"
	)
	try:
		identity.tax_regimes(COMPANY, "2026-12-31", "2026-01-01")
	except frappe.ValidationError:
		pass
	else:
		raise AssertionError("tax_regimes accepted a range that ends before it starts")
	number = identity.tax_registration(COMPANY, fields.TAX_NUMBER, "2026-05-01", "VAT")
	expect(number["elster_number"] == "1197081508154", f"the Steuernummer for VAT is {number}")
	vat = identity.tax_registration(COMPANY, fields.VAT_ID, "2026-05-01")
	expect(vat == {"kind": fields.VAT_ID, "number": "DE136695976"}, f"the VAT ID is {vat}")
	expect(
		identity.tax_registration(PARTNERSHIP, fields.VAT_ID, "2026-05-01") is None,
		"the partnership has a VAT ID",
	)
	expect(
		identity.legal_identity(COMPANY)["filing_house_number_suffix"] == "a", "the address for tax returns"
	)
	expect(len(identity.shareholders(COMPANY, "2026-05-01")) == 1, "the shareholders on 2026-05-01")
	expect(len(identity.establishments(COMPANY, "2025-05-01")) == 0, "an establishment before it existed")
	expect(
		len(identity.shareholders(PARTNERSHIP, "2026-05-01")) == 0,
		"the partnership has the shareholders of the other",
	)
	block = identity.legal_block(COMPANY, "2026-07-01", lang="de")
	expected = [
		COMPANY,
		"Sitz: Musterstadt",
		"Registergericht: Amtsgericht Berlin (Charlottenburg), HRB 12345",
		"Geschäftsführer: Max Mustermann",
		"Vorsitz des Aufsichtsrats: Moritz Muster",
	]
	expect(block["lines"][:5] == expected, f"the particulars in German are {block['lines']}")
	expect(block["lines"][5].startswith("Stammkapital: "), f"the capital reads {block['lines'][5]}")
	expect(
		block["lines"][6:] == ["USt-IdNr.: DE136695976", "Steuernummer: 97/815/08154"], f"{block['lines']}"
	)
	partnership = identity.legal_block(PARTNERSHIP, "2026-07-01", lang="de")
	expect(
		"Persönlich haftende Gesellschafterin: Muster Verwaltungs GmbH, Sitz Beispielstadt, Amtsgericht Köln, "
		"HRB 4711, Geschäftsführer Erika Mustermann" in partnership["lines"],
		f"the partnership's particulars are {partnership['lines']}",
	)
	expect(partnership["tax_number"] == "1096081508187", f"the partnership's Steuernummer {partnership}")
	for wrong in ("", None, "morgen"):
		try:
			identity.officers(COMPANY, wrong)
		except frappe.ValidationError:
			continue
		raise AssertionError(f"officers accepted the day {wrong!r}")
	try:
		identity.legal_identity("Keine Firma")
	except frappe.DoesNotExistError:
		pass
	else:
		raise AssertionError("an unknown company has an identity")
	jinja = frappe.get_hooks("jinja")["methods"]
	expect(
		"erp_germany.identity.erp_germany_legal_block" in jinja, f"the print formats lack the block: {jinja}"
	)
	return {"lines": block["lines"], "partnership": partnership["lines"]}


RIGHTS = (
	"select",
	"read",
	"write",
	"create",
	"delete",
	"submit",
	"cancel",
	"amend",
	"report",
	"export",
	"import",
	"share",
	"print",
	"email",
	"if_owner",
)


def rule_key(rule) -> tuple:
	return (rule.role, int(rule.permlevel or 0), *(int(rule.get(right) or 0) for right in RIGHTS))


def check_rules_kept() -> dict:
	"""Turning Company's rights into custom rules keeps every standard rule as it is and adds only the rules on level 1
	for the roles that see personal and tax data."""
	standard = {
		rule_key(rule) for rule in frappe.get_all("DocPerm", filters={"parent": "Company"}, fields=["*"])
	}
	custom = {
		rule_key(rule)
		for rule in frappe.get_all("Custom DocPerm", filters={"parent": "Company"}, fields=["*"])
	}
	missing = standard - custom
	expect(not missing, f"the custom rules of Company lost the standard rules {sorted(missing)}")
	added = custom - standard
	private = {(key[0], key[1]) for key in added if key[1] == fields.PRIVATE_LEVEL}
	expect(
		private == {(role, fields.PRIVATE_LEVEL) for role in fields.PRIVATE_ROLES},
		f"the custom rules of Company add on level 1 {sorted(added)}",
	)
	# Other apps add rules of their own roles, such as the user type Employee Self Service of HRMS; a rule of a role
	# that has a standard rule on the same level would be a changed standard rule.
	standard_roles = {(key[0], key[1]) for key in standard}
	changed = [key for key in added if (key[0], key[1]) in standard_roles]
	expect(not changed, f"standard rules of Company were changed: {changed}")
	return {"standard": len(standard), "added": sorted((key[0], key[1]) for key in added)}


def make_user(email: str, role: str) -> str:
	if not frappe.db.exists("User", email):
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": role, "send_welcome_email": 0}
		).insert(ignore_permissions=True)
		user.add_roles(role)
	frappe.db.commit()
	return email


def readers_of_company() -> dict[str, dict]:
	"""Every role that standard ERPNext lets read Company on level 0, with a user holding only that role: its user type
	and whether it may read the example company. A role whose users are no system users, such as one that a user type of
	HRMS limits to its own DocTypes, cannot read Company in standard ERPNext either."""
	found = {}
	roles = frappe.get_all(
		"DocPerm", filters={"parent": "Company", "permlevel": 0, "read": 1, "if_owner": 0}, pluck="role"
	)
	for role in sorted(set(roles) - {"System Manager", "Administrator"}):
		email = f"erp-germany-{frappe.scrub(role).replace('_', '-')}@example.com"
		make_user(email, role)
		user_type = frappe.db.get_value("User", email, "user_type")
		found[role] = {
			"user": email,
			"user_type": user_type,
			"has_role": role in frappe.get_roles(email),
			"reads": bool(frappe.has_permission("Company", "read", COMPANY, user=email)),
		}
		if not found[role]["reads"]:
			found[role]["why"] = why_not_read(email)
	return found


def why_not_read(user: str) -> dict:
	"""What Frappe's permission check says about a user who may not read the example company."""
	from frappe.permissions import get_role_permissions, has_user_permission

	frappe.local.permission_debug_log = []
	frappe.has_permission("Company", "read", COMPANY, user=user, debug=True)
	return {
		"roles": frappe.get_roles(user),
		"role_read": get_role_permissions(frappe.get_meta("Company"), user=user).get("read"),
		"user_permission": has_user_permission(frappe.get_doc("Company", COMPANY), user),
		"user_permissions": frappe.get_all(
			"User Permission", filters={"user": user}, fields=["allow", "for_value"]
		),
		"hooks": frappe.get_hooks("has_permission").get("Company", [])
		+ frappe.get_hooks("has_permission").get("*", []),
		"log": frappe.local.permission_debug_log[-8:],
	}


PRIVATE_VALUES = ("Muster Holding GmbH", "11000000", "1197081508154", "DE136695976-00001")
CHILD_FIELDS = {
	"Company Shareholder": ["shareholder_name", "tax_id_number", "street", "town"],
	"Company Establishment": ["municipality", "municipality_key", "trade_tax_number"],
	"Company Tax Registration": ["number", "elster_number", "tax_office"],
}


def private_queries(answers: dict | None = None) -> dict[str, list[str]]:
	"""The private values of the example company that the current user gets through list, report and value queries on
	the child tables; a refused query counts as none. answers, when given, collects what each query returned."""
	from frappe.client import get_list as client_get_list
	from frappe.client import get_value as client_get_value
	from frappe.desk.reportview import execute

	found: dict[str, list[str]] = {}
	for child, columns in CHILD_FIELDS.items():
		table = f"`tab{child}`"
		calls = {
			"get_list": lambda child=child, columns=columns: frappe.get_list(
				child, parent_doctype="Company", fields=["name", *columns], filters={"parent": COMPANY}
			),
			"client.get_list": lambda child=child, columns=columns: client_get_list(
				child, fields=["name", *columns], filters={"parent": COMPANY}, parent="Company"
			),
			"report view": lambda table=table, columns=columns: execute(
				"Company",
				fields=["name", *(f"{table}.`{column}`" for column in columns)],
				filters={"name": COMPANY},
			),
			"client.get_value": lambda child=child, columns=columns: client_get_value(
				child, columns, filters={"parent": COMPANY}, parent="Company"
			),
		}
		for way, call in calls.items():
			try:
				result = repr(call())
			except (frappe.PermissionError, frappe.ValidationError) as error:
				result = ""
				if answers is not None:
					answers[f"{child} {way}"] = f"{type(error).__name__}: {error}"[:120]
			else:
				if answers is not None:
					answers[f"{child} {way}"] = result[:120]
			finally:
				frappe.clear_messages()
			leaked = [value for value in PRIVATE_VALUES if value in result]
			found[f"{child} {way}"] = leaked
	return found


def check_reader() -> dict:
	readers = readers_of_company()
	# HRMS keeps the role Employee only for a user linked to an employee record, so a plain user does not hold it.
	desk = {
		role: row for role, row in readers.items() if row["user_type"] == "System User" and row["has_role"]
	}
	refused = [role for role, row in desk.items() if not row["reads"]]
	expect(
		desk and not refused, f"users of the desk with these roles may no longer read a company: {readers}"
	)
	role = "Sales User" if "Sales User" in desk else sorted(desk)[0]
	user = desk[role]["user"]
	frappe.set_user(user)
	try:
		expect(not identity.may_read_private(), f"{user} may read level 1 of Company")
		for name, call in (
			("shareholders", lambda: identity.shareholders(COMPANY, "2026-05-01")),
			("establishments", lambda: identity.establishments(COMPANY, "2026-05-01")),
			(
				"tax registration",
				lambda: identity.tax_registration(COMPANY, fields.TAX_NUMBER, "2026-05-01", "VAT"),
			),
		):
			try:
				found = call()
			except frappe.PermissionError:
				continue
			raise AssertionError(f"{user} gets the {name} instead of a refusal: {found}")
		ignored = identity.tax_registration(
			COMPANY, fields.TAX_NUMBER, "2026-05-01", "VAT", ignore_permissions=True
		)
		expect(ignored["number"] == "97/815/08154", f"ignore_permissions gave {ignored}")
		expect(
			identity.shareholders(COMPANY, "2026-05-01", ignore_permissions=True),
			"ignore_permissions gave none",
		)
		leaks = private_queries()
		expect(not any(leaks.values()), f"{user} reads private data through queries: {leaks}")
		officers = identity.officers(COMPANY, "2026-07-01")
		expect(officers and all("is_shareholder" not in row for row in officers), f"{user} gets {officers}")
		block = identity.legal_block(COMPANY, "2026-07-01", lang="de")
		expect("Steuernummer: 97/815/08154" in block["lines"], f"{user} prints {block['lines']}")
		expect(
			identity.tax_registration(COMPANY, fields.VAT_ID, "2026-05-01")["number"] == "DE136695976",
			f"{user} gets no VAT ID",
		)
		doc = frappe.get_doc("Company", COMPANY)
		expect(doc.company_name == COMPANY, f"{user} cannot load the company")
		expect(not doc.has_permlevel_access_to("shareholders"), f"{user} may read the field shareholders")
		expect(doc.has_permlevel_access_to("registered_office"), f"{user} may not read the registered office")
	finally:
		frappe.set_user("Administrator")
	# Accounts User reads level 0 (officers, tax regime) and may change nothing; Accounts Manager changes everything,
	# level 1 included.
	accountant = desk["Accounts User"]["user"]
	frappe.set_user(accountant)
	try:
		doc = frappe.get_doc("Company", COMPANY)
		expect(doc.has_permlevel_access_to("officers"), f"{accountant} may not read the officers")
		expect(doc.has_permlevel_access_to("tax_regimes"), f"{accountant} may not read the tax regime")
		expect(not doc.has_permission("write"), f"{accountant} may change the company")
		expect(not identity.may_read_private(), f"{accountant} may read level 1")
	finally:
		frappe.set_user("Administrator")
	manager = desk["Accounts Manager"]["user"]
	frappe.set_user(manager)
	try:
		doc = frappe.get_doc("Company", COMPANY)
		expect(doc.has_permission("write"), f"{manager} may not change the company")
		expect(
			doc.has_permlevel_access_to("shareholders", permission_type="write"),
			f"{manager} may not change the shareholders",
		)
		# The queries on the child tables are recorded for a reader, not required: the private data reach a reader
		# through the Company and the functions.
		answers: dict = {}
		private_queries(answers)
		doc = frappe.get_doc("Company", COMPANY)
		expect(doc.has_permlevel_access_to("shareholders"), f"{manager} may not read the field shareholders")
		expect(doc.get("shareholders"), f"{manager} loads the company without shareholders")
		expect(identity.shareholders(COMPANY, "2026-05-01"), f"{manager} gets no shareholders")
		expect(
			identity.tax_registration(COMPANY, fields.TAX_NUMBER, "2026-05-01", "VAT")["number"]
			== "97/815/08154",
			f"{manager} gets no tax number",
		)
	finally:
		frappe.set_user("Administrator")
	return {
		"manager_queries": answers,
		"user": user,
		"role": role,
		"readers": {role: (row["user_type"], row["has_role"], row["reads"]) for role, row in readers.items()},
	}


def check_ranges() -> dict:
	"""The functions for a range: rows valid on at least one day of it, by their first day, with the permissions of the
	functions for one day; the officer's own designation comes with the officers and stays out of the legal block."""
	found = identity.officers_between(COMPANY, "2026-06-01", "2026-07-31")
	names = [(row["officer_name"], row["officer_title"] or None) for row in found]
	expect(
		names
		== [
			("Erika Mustermann", None),
			("Moritz Muster", None),
			("Max Mustermann", "Geschäftsführer und Sprecher"),
		],
		f"the officers of June and July 2026 are {names}",
	)
	directors = identity.officers_between(COMPANY, "2026-07-01", "2026-12-31", [fields.MANAGING_DIRECTOR])
	expect([row["officer_name"] for row in directors] == ["Max Mustermann"], f"the directors are {directors}")
	block = identity.legal_block(COMPANY, "2026-07-01", lang="de")
	expect(not any("Sprecher" in line for line in block["lines"]), f"the legal block prints {block['lines']}")
	expect(identity.officers_between(COMPANY, "2025-01-01", "2025-12-31") == [], "officers in 2025")
	holders = identity.shareholders_between(COMPANY, "2025-12-01", "2026-01-31")
	expect(
		[row["shareholder_name"] for row in holders] == ["Muster Holding GmbH"],
		f"the shareholders are {holders}",
	)
	places = identity.establishments_between(COMPANY, "2026-01-01", "2026-01-01")
	expect([row["municipality_key"] for row in places] == ["11000000"], f"the establishments are {places}")
	for call in (
		lambda: identity.officers_between(COMPANY, "2026-12-31", "2026-01-01"),
		lambda: identity.shareholders_between(COMPANY, "2026-01-01", ""),
	):
		try:
			call()
		except frappe.ValidationError:
			continue
		raise AssertionError("a range function accepted a range that ends before it starts or no end")
	reader = make_user("erp-germany-range-reader@example.com", "Sales User")
	frappe.set_user(reader)
	try:
		expect(identity.officers_between(COMPANY, "2026-07-01", "2026-07-31"), f"{reader} gets no officers")
		expect(
			all(
				"is_shareholder" not in row
				for row in identity.officers_between(COMPANY, "2026-01-01", "2026-12-31")
			),
			f"{reader} sees who is a shareholder",
		)
		for private in (identity.shareholders_between, identity.establishments_between):
			try:
				private(COMPANY, "2026-01-01", "2026-12-31")
			except frappe.PermissionError:
				pass
			else:
				raise AssertionError(f"{reader} reads {private.__name__}")
			expect(
				private(COMPANY, "2026-01-01", "2026-12-31", ignore_permissions=True), "ignore_permissions"
			)
	finally:
		frappe.set_user("Administrator")
	return {"officers": len(found), "shareholders": len(holders), "establishments": len(places)}


def regime_spans(company: str) -> list[tuple]:
	return [
		(
			str(row.from_date),
			str(row.to_date) if row.to_date else None,
			row.vat_taxation,
			row.permanent_extension,
		)
		for row in frappe.get_doc("Company", company).tax_regimes
	]


REASON = "Antrag auf Dauerfristverlängerung 2027, abgegeben am 2027-02-10"


def latest_comment() -> tuple[int, str]:
	comments = frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Company", "reference_name": COMPANY, "comment_type": "Comment"},
		fields=["content"],
		order_by="creation desc",
	)
	return len(comments), (comments[0].content if comments else "")


def refusal(call) -> tuple[str, str]:
	try:
		call()
	except identity.TaxRegimeRefused as refused:
		return refused.code, str(refused)
	raise AssertionError("record_tax_regime recorded what it should refuse")


def change_spans(result: dict) -> list[tuple]:
	return [
		(
			str(change["from_date"]),
			str(change["to_date"]) if change["to_date"] else None,
			change["attribute"],
			change["old"],
			change["new"],
		)
		for change in result["changes"]
	]


def check_recording() -> dict:
	"""record_tax_regime, the one way another app writes the identity: a record applies to its range for the attributes
	it names, on an open-ended row starting on the day, on rows per calendar year and as False over True; it returns the
	changed stretches and leaves a comment with the reason; the same record again changes nothing; days without a row,
	a record without an attribute and a company that cannot be saved are refused with their code, the last without
	harming the caller's own work; and the caller needs the right to write the company unless it passes
	ignore_permissions."""
	reset(COMPANY, IDENTITY)
	found = {}
	try:
		comments_before, _content = latest_comment()
		first = identity.record_tax_regime(COMPANY, "2027-01-01", reason=REASON, permanent_extension=True)
		expect(
			change_spans(first) == [("2027-01-01", None, "permanent_extension", False, True)],
			f"recording on the open row starting on the day changed {first['changes']}",
		)
		expect(
			regime_spans(COMPANY)
			== [("2026-01-01", "2026-12-31", fields.AGREED, 0), ("2027-01-01", None, fields.RECEIVED, 1)],
			f"the tax regime after recording is {regime_spans(COMPANY)}",
		)
		count, content = latest_comment()
		expect(
			count == comments_before + 1 and REASON in content,
			f"the comment on the company reads {content!r}",
		)
		expect(
			"Permanent Extension" in content or "Dauerfristverlängerung" in content,
			f"the comment names no change: {content!r}",
		)
		again = identity.record_tax_regime(COMPANY, "2027-01-01", reason=REASON, permanent_extension=True)
		expect(
			not again["changed"] and again["changes"] == [],
			f"the same record again changed {again['changes']}",
		)
		expect(latest_comment()[0] == count, "the same record again left a comment")
		revoked = identity.record_tax_regime(
			COMPANY, "2027-07-01", reason="Widerruf der Dauerfristverlängerung", permanent_extension=False
		)
		expect(
			change_spans(revoked) == [("2027-07-01", None, "permanent_extension", True, False)],
			f"revoking the extension changed {revoked['changes']}",
		)
		expect(
			regime_spans(COMPANY)[1:]
			== [("2027-01-01", "2027-06-30", fields.RECEIVED, 1), ("2027-07-01", None, fields.RECEIVED, 0)],
			f"the tax regime after the revocation is {regime_spans(COMPANY)}",
		)
		found["unknown_days"] = refusal(
			lambda: identity.record_tax_regime(
				COMPANY, "2025-06-01", "2025-12-31", reason=REASON, small_business=True
			)
		)
		found["nothing"] = refusal(lambda: identity.record_tax_regime(COMPANY, "2027-01-01", reason=REASON))
		expect(found["unknown_days"][0] == "tax_regime.unknown_days", f"days without a row gave {found}")
		expect(found["nothing"][0] == "tax_regime.nothing", f"a record without an attribute gave {found}")

		reset(
			COMPANY,
			{
				**IDENTITY,
				"tax_regimes": [
					{"from_date": "2026-01-01", "to_date": "2026-12-31", "vat_taxation": fields.AGREED},
					{"from_date": "2027-01-01", "to_date": "2027-12-31", "vat_taxation": fields.AGREED},
				],
			},
		)
		year = identity.record_tax_regime(
			COMPANY, "2027-01-01", "2027-12-31", reason=REASON, permanent_extension=True
		)
		expect(
			change_spans(year) == [("2027-01-01", "2027-12-31", "permanent_extension", False, True)]
			and regime_spans(COMPANY)
			== [
				("2026-01-01", "2026-12-31", fields.AGREED, 0),
				("2027-01-01", "2027-12-31", fields.AGREED, 1),
			],
			f"recording one calendar year gave {year['changes']} and {regime_spans(COMPANY)}",
		)
		found["open_end_on_years"] = refusal(
			lambda: identity.record_tax_regime(COMPANY, "2027-01-01", reason=REASON, permanent_extension=True)
		)
		expect(
			found["open_end_on_years"][0] == "tax_regime.unknown_days", f"an open end on years gave {found}"
		)
		expect(
			"2028" in found["open_end_on_years"][1], f"the refusal names no day: {found['open_end_on_years']}"
		)

		frappe.db.set_value("Company", COMPANY, "tax_id", "DE1", update_modified=False)
		work = frappe.get_doc(
			{"doctype": "ToDo", "description": "erp-germany: the caller's own work"}
		).insert(ignore_permissions=True)
		spans_before, comments = regime_spans(COMPANY), latest_comment()[0]
		found["company_not_saved"] = refusal(
			lambda: identity.record_tax_regime(
				COMPANY, "2026-01-01", "2026-12-31", reason=REASON, small_business=True
			)
		)
		expect(
			found["company_not_saved"][0] == "tax_regime.company_not_saved",
			f"an unsavable company gave {found}",
		)
		expect("DE1" in found["company_not_saved"][1], f"the refusal hides the save's message: {found}")
		expect(frappe.db.exists("ToDo", work.name), "the failed save took the caller's own work with it")
		expect(regime_spans(COMPANY) == spans_before, "the failed save left the tax regime half written")
		expect(latest_comment()[0] == comments, "the failed save left a comment")
		frappe.delete_doc("ToDo", work.name, ignore_permissions=True)
		reset(COMPANY, IDENTITY)

		reader = make_user("erp-germany-range-reader@example.com", "Sales User")
		frappe.set_user(reader)
		try:
			try:
				identity.record_tax_regime(COMPANY, "2028-01-01", reason=REASON, permanent_extension=True)
			except frappe.PermissionError:
				pass
			else:
				raise AssertionError(f"{reader} recorded a tax regime without the right to write the company")
			done = identity.record_tax_regime(
				COMPANY, "2028-01-01", reason=REASON, permanent_extension=True, ignore_permissions=True
			)
		finally:
			frappe.set_user("Administrator")
		expect(
			done["changed"] and regime_spans(COMPANY)[-1] == ("2028-01-01", None, fields.RECEIVED, 1), "2028"
		)
		frappe.db.commit()
		return {
			"refused": {key: code for key, (code, _message) in found.items()},
			"spans": regime_spans(COMPANY),
		}
	finally:
		reset(COMPANY, IDENTITY)


def check_own_vat_id() -> dict:
	"""The company's own VAT ID as a row of the tax registrations: it comes before ERPNext's field tax_id, which here
	holds the Steuernummer, for every user, in the legal block and in the e-invoice; tax_id and a row naming two VAT IDs
	refuse saving."""
	from drafthorse.models.document import Document

	rows = [
		*IDENTITY["tax_registrations"],
		{"kind": fields.VAT_ID, "number": "DE136695976", "valid_from": "2026-03-01"},
	]
	reset(COMPANY, {**IDENTITY, "tax_id": "97/815/08154", "tax_registrations": rows})
	try:
		expect(identity.vat_id(COMPANY, "2026-05-01") == "DE136695976", "the VAT ID row is not the VAT ID")
		expect(identity.vat_id(COMPANY, "2026-02-28") == "", "a day before the row has a VAT ID")
		found = identity.tax_registration(COMPANY, fields.VAT_ID, "2026-05-01")
		expect(found == {"kind": fields.VAT_ID, "number": "DE136695976"}, f"tax_registration gives {found}")
		expect(identity.legal_identity(COMPANY)["vat_id"] == "DE136695976", "legal_identity misses the row")
		block = identity.legal_block(COMPANY, "2026-07-01", lang="de")
		expect("USt-IdNr.: DE136695976" in block["lines"], f"the legal block prints {block['lines']}")
		reader = make_user("erp-germany-range-reader@example.com", "Sales User")
		frappe.set_user(reader)
		try:
			expect(identity.vat_id(COMPANY, "2026-05-01") == "DE136695976", f"{reader} gets no VAT ID")
		finally:
			frappe.set_user("Administrator")

		def seller_schemes(written: list[tuple[str, str]]) -> list[tuple[str, str]]:
			"""The seller's registrations after the hook, starting from those eu_einvoice wrote."""
			document = Document()
			registrations = document.trade.agreement.seller.tax_registrations
			for scheme, value in written:
				item = registrations.empty_element()
				item.id = (scheme, value)
				registrations.add(item)
			invoice = frappe._dict(
				company=COMPANY, posting_date="2026-07-01", language="de", einvoice_profile="EN 16931"
			)
			einvoice.write_seller(invoice, "after_einvoice_generation", document)
			ram = "{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"
			seller = document.trade.agreement.seller.to_etree()
			return [
				(node.get("schemeID"), node.text) for node in seller.iter(f"{ram}ID") if node.get("schemeID")
			]

		replaced = seller_schemes([("VA", "DE999999995")])
		expect(
			replaced == [("VA", "DE136695976"), ("FC", "97/815/08154")], f"the e-invoice carries {replaced}"
		)
		left_out = seller_schemes([("FC", "97/815/08154")])
		expect(
			left_out == [("FC", "97/815/08154")], f"the hook added a VAT ID eu_einvoice left out: {left_out}"
		)
		conflict = refused(frappe.get_doc("Company", COMPANY), lambda doc: doc.set("tax_id", "DE999999995"))
		expect(
			"DE999999995" in conflict and "DE136695976" in conflict,
			f"two VAT IDs were refused with {conflict}",
		)
		company = frappe.get_doc("Company", COMPANY)
		company.tax_id = "DE136695976"
		company.save(ignore_permissions=True)
		expect(
			identity.vat_id(COMPANY, "2026-02-28") == "", "tax_id gives a VAT ID before the row was granted"
		)
		february = identity.legal_block(COMPANY, "2026-02-28", lang="de")["lines"]
		expect(not any("USt-IdNr." in line for line in february), f"February prints {february}")
		return {"replaced": replaced, "left_out": left_out, "conflict": conflict[:80]}
	finally:
		reset(COMPANY, IDENTITY)


def check_first_day_derived() -> dict:
	"""The marker First Day Derived: the readers of rows carry it, a person confirms it by unticking it, changing the first
	day clears it, and the German Baseline lists every derived row by its content, without names."""
	from erp_germany import baseline

	reset(COMPANY, IDENTITY)
	try:
		company = frappe.get_doc("Company", COMPANY)
		company.officers[0].first_day_derived = 1
		company.tax_regimes[0].first_day_derived = 1
		company.save(ignore_permissions=True)
		officers = identity.officers(COMPANY, "2026-03-01")
		expect(officers[0]["first_day_derived"] is True, f"officers do not carry the marker: {officers}")
		regimes = identity.tax_regimes(COMPANY, "2026-01-01", "2026-12-31")
		expect(
			regimes[0]["first_day_derived"] is True, f"the tax regime does not carry the marker: {regimes}"
		)
		notes = [
			text
			for report in baseline.preview("2026-07-01")["items"]
			if report["item"] == "derived_first_days"
			for text in report["changes"]
		]
		mine = [text for text in notes if text.startswith(COMPANY)]
		expect(len(mine) == 2, f"the German Baseline lists {notes}")
		expect(
			any("Managing Director" in text for text in mine), f"the officer is not named by its role: {mine}"
		)
		expect(not any("Erika" in text for text in mine), f"the German Baseline names a person: {mine}")
		company.reload()
		company.tax_regimes[0].first_day_derived = 0
		company.officers[0].from_date = "2026-01-02"
		company.save(ignore_permissions=True)
		company.reload()
		cleared = (company.officers[0].first_day_derived, company.tax_regimes[0].first_day_derived)
		expect(cleared == (0, 0), f"unticking and changing the first day left the markers {cleared}")
		return {"notes": len(mine), "cleared": cleared}
	finally:
		reset(COMPANY, IDENTITY)


def check_schema() -> dict:
	"""describe() tells another app what it may rely on, and ensure_identity_schema() may be called again and again."""
	from erp_germany import install

	described = identity.describe()
	expect(
		described["interface"] == identity.INTERFACE and described["schema"], f"describe() gives {described}"
	)
	expect(
		described["row_fields"] == {"first_day_derived": list(fields.TABLES)},
		f"describe() names the marker for {described['row_fields']}",
	)
	missing = [name for name in described["functions"] if not callable(getattr(identity, name, None))]
	expect(not missing, f"describe() names functions that do not exist: {missing}")
	install.ensure_identity_schema()
	install.ensure_identity_schema()
	meta = frappe.get_meta("Company")
	expect(all(meta.has_field(table) for table in fields.TABLES), "ensure_identity_schema lost a table")
	return {"interface": described["interface"], "functions": len(described["functions"])}


def check_einvoice() -> dict:
	"""The seller's legal data written into a drafthorse document, the one eu_einvoice hands to the hook, and read back
	from its XML."""
	from xml.etree import ElementTree

	from drafthorse.models.document import Document

	ram = "{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"
	document = Document()
	registrations = document.trade.agreement.seller.tax_registrations
	vat = registrations.empty_element()
	vat.id = ("VA", "DE136695976")
	registrations.add(vat)
	invoice = frappe._dict(
		company=COMPANY, posting_date="2026-07-01", language="de", einvoice_profile="EN 16931"
	)
	einvoice.write_seller(invoice, "after_einvoice_generation", document)
	seller = document.trade.agreement.seller.to_etree()
	schemes = [(node.get("schemeID"), node.text) for node in seller.iter(f"{ram}ID") if node.get("schemeID")]
	expect(schemes == [("VA", "DE136695976"), ("FC", "97/815/08154")], f"BT-31 and BT-32 read {schemes}")
	legal = seller.find(f"{ram}SpecifiedLegalOrganization/{ram}ID")
	expect(legal is not None and legal.text == "HRB 12345" and "schemeID" not in legal.attrib, "BT-30")
	description = seller.findtext(f"{ram}Description") or ""
	expect(description.startswith("Sitz: Musterstadt; Registergericht"), f"BT-33 reads {description}")
	hooks = frappe.get_hooks("doc_events")["Sales Invoice"]["after_einvoice_generation"]
	expect("erp_germany.einvoice.write_seller" in hooks, f"the hook is not registered: {hooks}")
	return {"xml": ElementTree.tostring(seller, encoding="unicode")[:200]}


def without_chart(check):
	"""Runs a check while ERPNext builds no chart of accounts for a company that has none, as it would on every save of
	the example company otherwise."""
	frappe.local.flags.ignore_chart_of_accounts = True
	try:
		return check()
	finally:
		frappe.local.flags.ignore_chart_of_accounts = False


def run() -> dict:
	frappe.local.lang = "en"
	return without_chart(
		lambda: {
			"fields": check_fields(),
			"saving": check_saving(),
			"functions": check_functions(),
			"ranges": check_ranges(),
			"recording": check_recording(),
			"own_vat_id": check_own_vat_id(),
			"first_day_derived": check_first_day_derived(),
			"schema": check_schema(),
			"rules": check_rules_kept(),
			"reader": check_reader(),
			"einvoice": check_einvoice(),
		}
	)
