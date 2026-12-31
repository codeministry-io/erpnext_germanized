"""The tax a payment contains when a company is taxed on payments received (section 20 UStG), for the apps that book it
or declare it (docs/schnittstellen.md).

The tax of a supply is then due when its consideration is received (section 13 (1) no. 1 (b) UStG), so each payment
of an invoice carries a part of the tax the invoice shows. One app books that part and another checks and declares it;
both take it from here, so that the books and the return cannot differ by a cent.

The functions hold for an invoice that is net amount plus tax at one rate. What does not fit that, such as an invoice
with several rates paid in parts, is for the caller to refuse. No statute names a rounding of the share: commercial
rounding to the cent is an assumption, and the payment that settles the invoice carries what is left of its tax, so
that the parts add up to the tax the invoice shows. This module needs neither Frappe nor a site."""

from decimal import Decimal
from fractions import Fraction

ZERO = Decimal("0.00")


class BeyondTax(ValueError):
	"""The payment would carry more than is left of the tax of the invoice, or less than nothing: ``amount`` is what it
	would carry, ``rest`` what is left."""

	def __init__(self, amount: Decimal, rest: Decimal):
		super().__init__(f"the payment would carry {amount} of a tax of which {rest} is left")
		self.amount = amount
		self.rest = rest


def _finite(value: object) -> Decimal:
	if not isinstance(value, Decimal):
		raise TypeError(f"an amount and a rate are Decimal, not {type(value).__name__}")
	if not value.is_finite():
		raise ValueError(f"{value} is no amount and no rate")
	return value


def tax_share(amount: Decimal, rate: Decimal) -> Decimal:
	"""The tax contained in an amount received at a rate in percent, amount * rate / (100 + rate), rounded to the cent,
	half a cent away from zero. It is computed as a fraction and rounded once, so that no amount is too large for the
	precision of the decimal context."""
	if _finite(rate) < 0:
		raise ValueError(f"{rate} is no rate")
	share = Fraction(_finite(amount)) * Fraction(rate) / (100 + Fraction(rate))
	cents = abs(share) * 100
	whole = (2 * cents.numerator + cents.denominator) // (2 * cents.denominator)
	# Built from its digits: a decimal operation would round a very large amount to the precision of the context.
	return Decimal((int(share < 0 and whole > 0), tuple(int(digit) for digit in str(whole)), -2))


def tax_of_payment(
	amount: Decimal, rate: Decimal, *, tax: Decimal, transferred: Decimal, settles: bool
) -> Decimal:
	"""The part of an invoice's ``tax`` that a payment of ``amount`` carries: its share, or, when it settles the
	invoice, what the earlier payments left (``transferred`` is what they carried). BeyondTax when that is more than
	is left or less than nothing."""
	rest = _finite(tax) - _finite(transferred)
	part = rest if settles else tax_share(amount, rate)
	if part < ZERO or part > rest:
		raise BeyondTax(part, rest)
	return part
