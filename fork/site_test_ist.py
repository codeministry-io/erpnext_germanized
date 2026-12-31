# ruff: noqa: T201 -- a script whose output is the log of the run
"""One company taxed on payments received through three apps on a site: ERP-Germany names its tax regime, Bankbote books
two part payments of an invoice from bank rows and moves the tax each contains, and Steuerbote computes the returns of the
three months from these books. Run by fork/site-test-ist.sh; the company and every amount are invented, and the helpers are
those of the tests of Bankbote and Steuerbote.

The invoice of 1,190.00 falls in the first month, 500.00 is paid in the second and 690.00 in the third. The tax arises
with the payment (section 13 (1) no. 1 (b) UStG): 500.00 contains 79.83 and the rest of 190.00 is 110.17. The form takes
the base in full euros and its tax from that base, which is why Kz 83 is 79.80 and 110.01."""

import sys
from datetime import date

import frappe
from frappe.utils import add_months, get_first_day, getdate

GROSS, FIRST, REST = 1190.0, 500.0, 690.0


def check(what: str, found: object, expected: object) -> None:
	if found != expected:
		raise AssertionError(f"{what}: {found!r}, not {expected!r}")
	print(f"{what}: {found}")


def book(site, invoice: str, amount: float, day: date) -> str:
	"""The payment as a rule of a sister app has Bankbote book it, by an accountant."""
	from bankbote import interface
	from bankbote.tests import reconciliation_data as data
	from bankbote.tests import reconciliation_site as s

	row = s.bank_row(site.giro, amount, iban=data.CUSTOMER_IBAN, days_ago=(getdate() - day).days)
	spec = {
		"doctype": "Payment Entry",
		"bank_transaction": row,
		"remark": "Site test of the Ist-Versteuerung",
		"payment_type": "Receive",
		"party_type": "Customer",
		"party": s.CUSTOMER,
		"amount": f"{amount:.2f}",
		"references": [{"doctype": "Sales Invoice", "name": invoice, "amount": f"{amount:.2f}"}],
	}
	frappe.set_user(s.ACCOUNTANT)
	try:
		check(f"Bankbote accepts {amount:.2f}", interface.check_voucher(spec), {"ok": True})
		answer = interface.book_voucher(spec)
	finally:
		frappe.set_user("Administrator")
	check(
		f"Bankbote books {amount:.2f} without a notice",
		(answer.get("ok"), answer.get("notices")),
		(True, None),
	)
	return answer["voucher"]["name"]


def vat_return(company: str, month: date) -> tuple[dict, list]:
	"""The Kennzahlen of the calculated return of a month and its receipts."""
	doc = frappe.get_doc(
		{
			"doctype": "VAT Return",
			"company": company,
			"year": month.year,
			"rhythm": "monthly",
			"period_index": month.month,
		}
	).insert()
	doc.calculate()
	doc.reload()
	check(f"taxation of {month:%Y-%m}", doc.taxation, "Ist")
	for hint in doc.hints:
		print(f"  hint {hint.severity} {hint.code}")
	return (
		{row.kennzahl: float(row.reported) for row in doc.kennzahlen},
		[
			(row.payment, row.invoice, float(row.expected_transfer), float(row.booked_transfer))
			for row in doc.receipts
		],
	)


def run() -> None:
	from bankbote.reconciliation import facts, tax_regime
	from bankbote.tests import reconciliation_site as s
	from steuerbote.tests import helpers as steuerbote

	invoiced, paid, settled = (getdate(add_months(get_first_day(getdate()), -back)) for back in (3, 2, 1))
	company = s.COMPANY
	site = s.make_site()
	accounts = s.make_vat_transfer_accounts()
	revenue = s.numbered_account("8400", "Erlöse 19 % USt", "Direct Income", "Income", "Income Account", 0)

	# The regime is saved with the Company, as a person records it, and both apps read these rows.
	steuerbote.make_settings(
		company,
		[(year, "monthly", 1) for year in sorted({invoiced.year, paid.year, settled.year})],
		street="Musterstraße 1",
		postal_code="12345",
		city="Musterstadt",
	)
	steuerbote.set_identity(company, tax_regimes=steuerbote.regime_rows(received=range(2020, 2031)))
	check(
		"Bankbote reads the regime of the company",
		tax_regime.taxation(company, paid, paid).on(paid),
		facts.RECEIVED_CONSIDERATION,
	)
	check("mapping of Steuerbote", steuerbote.make_mapping(company).taxation, "Ist")

	frappe.db.set_single_value("Accounts Settings", "merge_similar_account_heads", 1)
	settings = frappe.get_doc("Reconciliation Settings", company)
	settings.set(
		"vat_transfer_accounts",
		[{"not_due_account": not_due, "due_account": due} for not_due, due in accounts.pairs()],
	)
	settings.save()

	invoice = s.sales_invoice(
		1000.0,
		days_ago=(getdate() - invoiced.replace(day=10)).days,
		items=[{"item_code": s.ITEM, "qty": 1, "rate": 1000.0, "income_account": revenue}],
		**s.taxes_of(accounts.template_19),
	)
	first = book(site, invoice, FIRST, paid.replace(day=10))
	rest = book(site, invoice, REST, settled.replace(day=10))
	for voucher, tax in ((first, 79.83), (rest, 110.17)):
		rows = [
			(row.account_head, row.add_deduct_tax, row.tax_amount)
			for row in frappe.get_doc("Payment Entry", voucher).taxes
		]
		check(
			f"tax moved by {voucher}",
			rows,
			[(accounts.not_due_19, "Deduct", tax), (accounts.due_19, "Add", tax)],
		)
	check(
		"open amount of the invoice", frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount"), 0
	)
	frappe.db.commit()

	kennzahlen, receipts = vat_return(company, invoiced)
	check("month of the invoice", (kennzahlen.get("81"), kennzahlen.get("83"), receipts), (None, 0.0, []))
	kennzahlen, receipts = vat_return(company, paid)
	check("month of the part payment", (kennzahlen.get("81"), kennzahlen.get("83")), (420.0, 79.8))
	check("receipts of the part payment", receipts, [(first, invoice, 79.83, 79.83)])
	kennzahlen, receipts = vat_return(company, settled)
	check("month of the rest", (kennzahlen.get("81"), kennzahlen.get("83")), (579.0, 110.01))
	check("receipts of the rest", receipts, [(rest, invoice, 110.17, 110.17)])


if __name__ == "__main__":
	frappe.init(site=sys.argv[1], sites_path=".")
	frappe.connect()
	frappe.set_user("Administrator")
	try:
		run()
	finally:
		frappe.destroy()
