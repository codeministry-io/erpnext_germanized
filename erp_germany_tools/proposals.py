"""The pull requests of the workflow App versions that a newer proposal of the same workflow replaces."""

import json
import re
from collections.abc import Sequence
from typing import TypedDict

# The workflow names its branch update/apps-$(date -u +%Y%m%d) and opens the pull request against main.
PROPOSAL_BRANCH = re.compile(r"update/apps-\d{8}")
PROPOSAL_BASE = "main"


class Pull(TypedDict):
	"""One pull request as gh pr list prints it with the fields superseded reads."""

	number: int
	headRefName: str
	baseRefName: str
	isCrossRepository: bool


def parse_pulls(text: str) -> list[Pull]:
	"""The pull requests as `gh pr list --json number,headRefName,baseRefName,isCrossRepository` prints them."""
	try:
		pulls = json.loads(text)
	except json.JSONDecodeError as error:
		raise ValueError(f"the pull requests are no JSON: {error}") from error
	if not isinstance(pulls, list):
		raise ValueError("the pull requests are no JSON list")
	for index, pull in enumerate(pulls, start=1):
		if not isinstance(pull, dict):
			raise ValueError(f"pull request {index} is no JSON object")
		# bool is a subclass of int, so a number of true or false needs the exact type.
		if wrong := [name for name, kind in Pull.__annotations__.items() if type(pull.get(name)) is not kind]:
			raise ValueError(f"pull request {index} lacks or mistypes {', '.join(wrong)}")
	return pulls


def superseded(pulls: Sequence[Pull], current: int) -> list[int]:
	"""The numbers of the open proposals other than `current`: pull requests into main from a branch
	update/apps-YYYYMMDD of this repository, never from a fork."""
	return sorted(
		pull["number"]
		for pull in pulls
		if pull["number"] != current
		and pull["baseRefName"] == PROPOSAL_BASE
		and pull["isCrossRepository"] is False
		and PROPOSAL_BRANCH.fullmatch(pull["headRefName"])
	)
