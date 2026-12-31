"""Document numbering per company without a site: the company's document prefix, the series a document type numbers
by, the Document Naming Rules the settings stand for, and the number ranges of customers and suppliers.

A rule's prefix is ``.DOCPREFIX.`` followed by the series of its row: Frappe replaces DOCPREFIX by the prefix of the
document's company (naming_series_variables) and counts per resulting prefix, so per company, document type and year."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from erp_germany.terms import Term

VARIABLE = "DOCPREFIX"
MARKER = f".{VARIABLE}."
SETTINGS = "Document Numbering Settings"
# Above any rule a user creates by hand without thinking of priorities, so an enabled row wins.
PRIORITY = 100
PREFIX = re.compile(r"[A-Za-z0-9][A-Za-z0-9/_-]{0,11}")
FIELD = re.compile(r"\{([^}]*)\}")
PARTIES = {
	"Customer": ("number_customers", "customer_from", "customer_to"),
	"Supplier": ("number_suppliers", "supplier_from", "supplier_to"),
}


@dataclass(frozen=True)
class Problem:
	message: str
	args: tuple = ()


def check_prefix(prefix: str | None) -> list[Problem]:
	"""A document prefix is up to twelve letters, digits, slashes, underscores or hyphens, starting with a letter or
	digit; empty means the company's abbreviation."""
	if not prefix or PREFIX.fullmatch(prefix):
		return []
	return [
		Problem(
			"The document prefix {0} may hold up to twelve letters, digits, /, _ or -, starting with a letter or digit.",
			(prefix,),
		)
	]


def prefix_for(document_prefix: str | None, abbr: str | None) -> str:
	"""The prefix of the company's document numbers: its own, else its abbreviation and a hyphen."""
	if document_prefix:
		return document_prefix
	return f"{abbr}-" if abbr else ""


def _dotted(pattern: str) -> str:
	"""A series without its counter: the parts between dots that are no run of #."""
	return ".".join(part for part in pattern.split(".") if part and not part.startswith("#"))


def initials(doctype: str) -> str:
	return "".join(word[0] for word in doctype.split() if word).upper()


def propose_series(doctype: str, naming_series: str | None, autoname: str | None) -> str:
	"""The series a document type numbers by after the company prefix, taken from its own naming: the default of its
	naming series, else its autoname pattern; the initials of the DocType where it has neither."""
	autoname = (autoname or "").strip()
	pattern = ""
	if naming_series and naming_series.strip():
		pattern = naming_series.strip()
	elif autoname.lower().startswith("format:"):
		pattern = FIELD.sub(lambda match: f".{match.group(1)}.", autoname[len("format:") :])
	elif "#" in autoname and ":" not in autoname:
		pattern = autoname
	series = _dotted(pattern)
	return series or f"{initials(doctype)}-.YYYY.-"


def rule_prefix(series: str) -> str:
	return MARKER + series


def check_rows(rows: Sequence[dict]) -> list[Problem]:
	"""Each document type once, with a series that leaves the counter and the company prefix to the settings."""
	problems = []
	seen = set()
	for number, row in enumerate(rows, 1):
		doctype, series = row.get("document_type"), (row.get("series") or "").strip()
		if doctype in seen:
			problems.append(Problem("Row {0}: {1} is listed twice.", (number, Term(doctype))))
		seen.add(doctype)
		if not series:
			problems.append(Problem("Row {0}: {1} needs a series.", (number, Term(doctype))))
		elif "#" in series or VARIABLE in series:
			problems.append(
				Problem(
					"Row {0}: the series of {1} holds neither # nor DOCPREFIX; the settings add the company prefix and the counter.",
					(number, Term(doctype)),
				)
			)
		digits = int(row.get("digits") or 0)
		if not 3 <= digits <= 10:
			problems.append(Problem("Row {0}: {1} needs 3 to 10 digits.", (number, Term(doctype))))
	return problems


def check_ranges(settings: dict) -> list[Problem]:
	"""Each enabled range runs from a positive number to a larger one; the ranges of customers and suppliers are apart."""
	problems = []
	spans = {}
	for doctype, (enabled, start, end) in PARTIES.items():
		if not settings.get(enabled):
			continue
		low, high = int(settings.get(start) or 0), int(settings.get(end) or 0)
		if low < 1 or high <= low:
			problems.append(
				Problem(
					"The numbers of {0} need a range from a positive number to a larger one.",
					(Term(doctype),),
				)
			)
			continue
		spans[doctype] = (low, high)
	if len(spans) == 2:
		(low, high), (other_low, other_high) = spans["Customer"], spans["Supplier"]
		if low <= other_high and other_low <= high:
			problems.append(Problem("The ranges of customer and supplier numbers overlap.", ()))
	return problems


def highest_in_range(names: Iterable[str], start: int, end: int) -> int | None:
	"""The highest name in the range that is a plain number."""
	numbers = [int(name) for name in names if name and name.isdigit() and start <= int(name) <= end]
	return max(numbers) if numbers else None


def split_name(name: str, length: int, digits: int) -> tuple[str | None, int]:
	"""The prefix and the counter of a name a rule gave: the prefix has the length of the resolved prefix, the counter
	at least its digits and nothing but digits; (None, 0) for any other name, such as an amended one."""
	prefix, rest = name[:length], name[length:]
	if len(rest) < digits or not rest.isdigit():
		return None, 0
	return prefix, int(rest)


def counter_for(start: int, highest: int | None) -> int:
	"""The counter of a range: the last number given, so the next is the one after it."""
	return max(start - 1, highest or 0)


def company_fields(insert_after: str, module: str) -> list[dict]:
	"""The field on Company that holds the document prefix, in a section of its own on the tab Legal and Tax."""
	return [
		{
			"fieldname": "numbering_section",
			"label": "Document Numbering",
			"fieldtype": "Section Break",
			"insert_after": insert_after,
			"module": module,
		},
		{
			"fieldname": "document_prefix",
			"label": "Document Prefix",
			"fieldtype": "Data",
			"insert_after": "numbering_section",
			"description": "Starts every document number of this company where the Document Numbering Settings number a document type, such as MG-; empty: the abbreviation of the company and a hyphen",
			"translatable": 0,
			"module": module,
		},
	]
