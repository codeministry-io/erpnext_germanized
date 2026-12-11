"""The image builds no app from a fork at the moment, so FORKS is empty; the tests of the fork handling register the
example fork they use, the same one in every test."""

import pytest

from erp_germany_tools.apps import FORKS

EXAMPLE_FORK = "https://github.com/encircle360-oss/erpnext_germany"
EXAMPLE_UPSTREAM = "https://github.com/alyf-de/erpnext_germany"


@pytest.fixture(autouse=True)
def example_fork(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setitem(FORKS, EXAMPLE_FORK, EXAMPLE_UPSTREAM)
