import json

import pytest

from erp_germany_tools.proposals import parse_pulls, superseded


def pull(number: int, head: str = "update/apps-20261207", base: str = "main", fork: bool = False) -> dict:
	return {"number": number, "headRefName": head, "baseRefName": base, "isCrossRepository": fork}


def test_every_older_proposal_is_superseded_by_the_new_one():
	pulls = [pull(84), pull(96, "update/apps-20261214"), pull(65, "update/apps-20261130")]
	assert superseded(pulls, 96) == [65, 84]


def test_the_new_proposal_alone_supersedes_nothing():
	assert superseded([pull(96, "update/apps-20261214")], 96) == []


@pytest.mark.parametrize(
	"other",
	[
		pull(90, "feature/update/apps-20261207"),
		pull(90, "update/apps-20261207-fix"),
		pull(90, "update/apps-2026120"),
		pull(90, "update/apps-abcdefgh"),
		pull(90, "update/apps-"),
		pull(90, "ci/close-superseded-app-proposals"),
		pull(90, base="release"),
		pull(90, fork=True),
	],
	ids=["prefix", "suffix", "seven-digits", "letters", "no-date", "other-branch", "other-base", "fork"],
)
def test_nothing_but_an_own_proposal_against_main_is_superseded(other):
	assert superseded([other, pull(96, "update/apps-20261214")], 96) == []


def test_the_pull_requests_are_read_as_gh_pr_list_prints_them():
	text = json.dumps([pull(84), pull(96, "update/apps-20261214")])
	assert parse_pulls(text) == [pull(84), pull(96, "update/apps-20261214")]


def test_no_open_pull_request_is_an_empty_list():
	assert parse_pulls("[]\n") == []


@pytest.mark.parametrize(
	("text", "problem"),
	[
		("", "the pull requests are no JSON"),
		('{"number": 84}', "the pull requests are no JSON list"),
		("[84]", "pull request 1 is no JSON object"),
		(
			json.dumps([{"number": 84}]),
			"pull request 1 lacks or mistypes headRefName, baseRefName, isCrossRepository",
		),
		(json.dumps([pull(84) | {"number": "84"}]), "pull request 1 lacks or mistypes number"),
		(json.dumps([pull(84) | {"number": True}]), "pull request 1 lacks or mistypes number"),
		(json.dumps([pull(84), pull(85) | {"isCrossRepository": "false"}]), "pull request 2 lacks"),
		(json.dumps([pull(84) | {"baseRefName": None}]), "pull request 1 lacks or mistypes baseRefName"),
	],
)
def test_a_list_in_another_shape_is_refused(text, problem):
	with pytest.raises(ValueError, match=problem):
		parse_pulls(text)
