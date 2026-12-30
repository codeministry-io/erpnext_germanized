"""Rows that hold from one day to another, both days included, such as a managing director's term of office or a
tax registration. An open end holds without limit."""

from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Period:
	start: date
	end: date | None = None

	def covers(self, day: date) -> bool:
		return self.start <= day and (self.end is None or day <= self.end)

	def overlaps(self, other: Period) -> bool:
		return self.covers(other.start) or other.covers(self.start)

	def is_reversed(self) -> bool:
		return self.end is not None and self.end < self.start


def valid_on[Row](rows: Iterable[Row], day: date, period: Callable[[Row], Period | None]) -> list[Row]:
	"""The rows whose period covers the day, in their order; a row without a start holds on no day."""
	return [row for row in rows if (span := period(row)) is not None and span.covers(day)]


def valid_between[Row](
	rows: Iterable[Row], start: date, end: date | None, period: Callable[[Row], Period | None]
) -> list[Row]:
	"""The rows whose period covers at least one day from start to end, both included (no end: without limit), in their
	order."""
	span = Period(start, end)
	return [row for row in rows if (held := period(row)) is not None and held.overlaps(span)]


def overlapping_pairs[Row](
	rows: Sequence[Row],
	period: Callable[[Row], Period | None],
	key: Callable[[Row], Hashable],
	clash: Callable[[Hashable, Hashable], bool] | None = None,
) -> list[tuple[int, int]]:
	"""The pairs of row numbers, counted from 1, whose keys clash and whose periods overlap. Keys clash when they are
	equal, or when the clash function says so."""
	clashes = clash or (lambda first, second: first == second)
	found = []
	for first in range(len(rows)):
		for second in range(first + 1, len(rows)):
			one, other = period(rows[first]), period(rows[second])
			if one is None or other is None:
				continue
			if clashes(key(rows[first]), key(rows[second])) and one.overlaps(other):
				found.append((first + 1, second + 1))
	return found


def change_days[Row](rows: Iterable[Row], period: Callable[[Row], Period | None]) -> list[date]:
	"""Every day on which a row starts, sorted and each once: the days on which the set of valid rows can grow."""
	return sorted({span.start for row in rows if (span := period(row)) is not None})
