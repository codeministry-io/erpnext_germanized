"""The tax a payment contains when a company is taxed on payments received."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from erp_germany import vat_share

CASES = json.loads((Path(__file__).parent / "vat_share_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES["shares"], ids=lambda case: f"{case['amount']} at {case['rate']}")
def test_the_share_of_an_amount(case):
	share = vat_share.tax_share(Decimal(case["amount"]), Decimal(case["rate"]))
	assert str(share) == case["share"]


@pytest.mark.parametrize("case", CASES["invoices"], ids=lambda case: case["name"])
def test_the_payments_of_an_invoice_add_up_to_its_tax(case):
	tax, rate = Decimal(case["tax"]), Decimal(case["rate"])
	open_amount, transferred, moves = Decimal(case["gross"]), Decimal(0), []
	for payment in case["payments"]:
		open_amount -= Decimal(payment)
		move = vat_share.tax_of_payment(
			Decimal(payment), rate, tax=tax, transferred=transferred, settles=open_amount == 0
		)
		transferred += move
		moves.append(str(move))
	assert moves == case["moves"]
	assert open_amount == 0
	assert transferred == tax


def test_a_share_is_rounded_once_from_the_exact_fraction():
	"""A division in the precision of the context (28 digits) would lose the cents of a very large amount."""
	amount = Decimal("119000000000000000000000000000.00")
	assert vat_share.tax_share(amount, Decimal(19)) == Decimal("19000000000000000000000000000.00")


def test_half_a_cent_goes_away_from_zero():
	assert vat_share.tax_share(Decimal("0.03"), Decimal(20)) == Decimal("0.01")
	assert vat_share.tax_share(Decimal("-0.03"), Decimal(20)) == Decimal("-0.01")


def test_a_share_below_half_a_cent_is_nothing_without_a_sign():
	assert str(vat_share.tax_share(Decimal("-0.01"), Decimal(19))) == "0.00"


@pytest.mark.parametrize(
	("transferred", "settles"),
	[("190.01", True), ("190.00", False), ("150.00", False)],
	ids=["more than the tax went before", "a payment after the whole tax", "a share beyond the rest"],
)
def test_a_payment_beyond_the_tax_of_the_invoice_is_refused(transferred, settles):
	with pytest.raises(vat_share.BeyondTax) as refused:
		vat_share.tax_of_payment(
			Decimal("500.00"),
			Decimal(19),
			tax=Decimal("190.00"),
			transferred=Decimal(transferred),
			settles=settles,
		)
	assert refused.value.rest == Decimal("190.00") - Decimal(transferred)
	assert refused.value.amount == (refused.value.rest if settles else Decimal("79.83"))


@pytest.mark.parametrize("wrong", [1.19, 119, "119.00", None])
def test_only_decimals_are_taken(wrong):
	with pytest.raises(TypeError, match="Decimal"):
		vat_share.tax_share(wrong, Decimal(19))
	with pytest.raises(TypeError, match="Decimal"):
		vat_share.tax_share(Decimal("119.00"), wrong)
	with pytest.raises(TypeError, match="Decimal"):
		vat_share.tax_of_payment(
			Decimal("119.00"), Decimal(19), tax=wrong, transferred=Decimal(0), settles=True
		)


@pytest.mark.parametrize(
	("amount", "rate"), [("NaN", "19"), ("Infinity", "19"), ("119", "NaN"), ("119", "-1")]
)
def test_an_amount_or_a_rate_that_is_none_is_refused(amount, rate):
	with pytest.raises(ValueError):
		vat_share.tax_share(Decimal(amount), Decimal(rate))
