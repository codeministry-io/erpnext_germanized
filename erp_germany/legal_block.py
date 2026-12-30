"""The particulars a business letter and an invoice must carry, from a company's legal identity: legal form, registered
office, register court and number, the management and the chair of the supervisory board (section 35a GmbHG,
section 80 AktG, sections 37a and 125a HGB), the capital where it is stated, VAT ID and Steuernummer (section 14 (4)
no. 2 UStG). The texts are English and pass through a translation function; amounts through a formatting function."""

from collections.abc import Callable, Sequence

from erp_germany import identity_fields as fields

Translate = Callable[[str], str]
Money = Callable[[float], str]


def court_name(court: str) -> str:
	"""The register court as it is written, the local court of a town named in full."""
	court = (court or "").strip()
	if not court or court.casefold().startswith(("amtsgericht", "local court")):
		return court
	return f"Amtsgericht {court}"


def register(register_type: str | None, number: str | None) -> str:
	return " ".join(part for part in ((register_type or "").strip(), (number or "").strip()) if part)


def _names(officers: Sequence[dict], *roles: str) -> list[str]:
	return [row["officer_name"] for role in roles for row in officers if row.get("role") == role]


def partner(row: dict, translate: Translate) -> str:
	"""A personally liable partner as printed: a person by name; a company with its registered office, register and
	managing directors (sections 125a and 177a HGB)."""
	_ = translate
	if row.get("officer_kind") != fields.FIRM:
		return row["officer_name"]
	parts = [row["officer_name"]]
	if row.get("firm_registered_office"):
		parts.append(f"{_('registered office')} {row['firm_registered_office']}")
	court = court_name(row.get("firm_register_court") or "")
	number = register(row.get("firm_register_type"), row.get("firm_register_number"))
	parts += [part for part in (court, number) if part]
	directors = [
		line.strip() for line in (row.get("firm_managing_directors") or "").splitlines() if line.strip()
	]
	if directors:
		parts.append(f"{_('managing directors')} {', '.join(directors)}")
	return ", ".join(parts)


def legal_form(identity: dict) -> str:
	form = identity.get("legal_form") or ""
	return (identity.get("legal_form_other") or "") if form == fields.OTHER_FORM else form


def _line(label: str, values: Sequence[str]) -> list[str]:
	return [f"{label}: {', '.join(values)}"] if values else []


def build(
	identity: dict,
	officers: Sequence[dict],
	tax_number: str,
	translate: Translate,
	money: Money,
) -> dict:
	"""The particulars as values and as lines. identity holds the fields of legal_identity, officers the officers in
	office on the day."""
	_ = translate
	chair = _names(officers, fields.BOARD_CHAIR)
	board = [f"{name} ({_('Chair')})" for name in chair] + _names(officers, fields.BOARD_MEMBER)
	directors = _names(officers, fields.MANAGING_DIRECTOR)
	supervisory = _names(officers, fields.SUPERVISORY_CHAIR)
	capital = ""
	if identity.get("share_capital"):
		capital = money(identity["share_capital"])
		if identity.get("outstanding_contributions"):
			capital += f", {_('outstanding contributions')} {money(identity['outstanding_contributions'])}"
	result = {
		"company_name": identity.get("company_name") or "",
		"legal_form": legal_form(identity),
		"registered_office": identity.get("registered_office") or "",
		"register": register(identity.get("register_type"), identity.get("register_number")),
		"register_court": court_name(identity.get("register_court") or ""),
		"managing_directors": directors,
		"liable_partners": [
			partner(row, translate) for row in officers if row.get("role") == fields.LIABLE_PARTNER
		],
		"executive_board": board,
		"supervisory_board_chair": supervisory[0] if supervisory else "",
		"share_capital": capital,
		"vat_id": identity.get("vat_id") or "",
		"tax_number": tax_number or "",
	}
	result["lines"] = lines(result, officers, identity.get("legal_form") or "", translate)
	return result


def lines(block: dict, officers: Sequence[dict], legal_form: str, translate: Translate) -> list[str]:
	_ = translate
	found = [block["company_name"]] if block["company_name"] else []
	if block["registered_office"]:
		found.append(f"{_('Registered office')}: {block['registered_office']}")
	if block["register_court"] or block["register"]:
		court = ", ".join(part for part in (block["register_court"], block["register"]) if part)
		found.append(f"{_('Register court')}: {court}")
	directors = block["managing_directors"]
	found += _line(_("Managing directors") if len(directors) > 1 else _("Managing director"), directors)
	found += _line(_("Executive board"), block["executive_board"])
	partners = block["liable_partners"]
	found += [f"{_('Personally liable partner')}: {name}" for name in partners]
	found += _line(_("Liquidators"), _names(officers, fields.LIQUIDATOR))
	found += _line(_("Owner"), _names(officers, fields.OWNER))
	if block["supervisory_board_chair"]:
		found.append(f"{_('Chair of the supervisory board')}: {block['supervisory_board_chair']}")
	if block["share_capital"]:
		label = _("Capital stock") if legal_form in fields.STOCK_CORPORATIONS else _("Share capital")
		found.append(f"{label}: {block['share_capital']}")
	if block["vat_id"]:
		found.append(f"{_('VAT ID')}: {block['vat_id']}")
	if block["tax_number"]:
		found.append(f"{_('Tax number')}: {block['tax_number']}")
	return found


def match_court(value: str | None, courts: Sequence[str]) -> str | None:
	"""The entry of a list of register courts that a court written as free text means: equal after dropping the word
	Amtsgericht, ignoring case and spaces; None where none or several match."""
	wanted = _court_key(value)
	if not wanted:
		return None
	found = [court for court in courts if court and _court_key(court) == wanted]
	return found[0] if len(found) == 1 else None


def _court_key(value: str | None) -> str:
	text = " ".join((value or "").split()).casefold()
	return text.removeprefix("amtsgericht").strip()
