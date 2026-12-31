"""Values in messages as the user reads them: a day in the date format of the site or user, a number in its number
format, a term of the app translated, any other text as it is. Every message of the app formats its values through
shown()."""

import datetime

from frappe import _
from frappe.utils import fmt_money, format_datetime, formatdate

from erp_germany.terms import Term


def shown(value) -> str:
	if isinstance(value, datetime.datetime):
		return format_datetime(value)
	if isinstance(value, datetime.date):
		return formatdate(value)
	if isinstance(value, bool):
		return _("Yes") if value else _("No")
	if isinstance(value, float):
		return fmt_money(value, precision=0 if value.is_integer() else 2)
	if isinstance(value, Term):
		return _(value)
	return str(value)


def message(template: str, args=()) -> str:
	"""The translated template with its values shown()."""
	return _(template).format(*(shown(arg) for arg in args))
