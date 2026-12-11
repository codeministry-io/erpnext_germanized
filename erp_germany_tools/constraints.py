"""Frappe's requirements as constraints for every uv pip install of the build.

`bench init` and `bench get-app` install each app with a `uv pip install` of its own. Like pip, uv resolves only
the requirements of the app it installs and does not check them against the packages already in the
environment, so an app can move a package that Frappe pins past Frappe's range: ERPNext requires
`holidays~=0.87`, holidays 0.110 requires `python-dateutil>=4`, and Frappe requires `python-dateutil~=2.9.0.post0`.
With the dependencies of Frappe's pyproject.toml in the file that `UV_CONSTRAINT` names, uv chooses versions of
an app's requirements that agree with Frappe, or stops the build when there are none.
"""

import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path


def constraints(pyproject: str) -> list[str]:
	"""The dependencies of the project in the text of a pyproject.toml, as written there."""
	try:
		project = tomllib.loads(pyproject).get("project", {})
	except tomllib.TOMLDecodeError as error:
		raise ValueError(f"the pyproject.toml cannot be read: {error}") from error
	dependencies = project.get("dependencies")
	if (
		not isinstance(dependencies, list)
		or not dependencies
		or not all(isinstance(requirement, str) and requirement.strip() for requirement in dependencies)
	):
		raise ValueError("the pyproject.toml has no list of dependencies in [project]")
	return dependencies


def main(argv: Sequence[str]) -> int:
	"""Print the constraints of the pyproject.toml of the only argument, one per line.

	The image build runs this module on its own, `python -m erp_germany_tools.constraints PYPROJECT`, so that the
	layer it writes depends on this file only and not on every tool of the package.
	"""
	if len(argv) != 1:
		print("usage: python -m erp_germany_tools.constraints PYPROJECT", file=sys.stderr)  # noqa: T201
		return 1
	print("\n".join(constraints(Path(argv[0]).read_text(encoding="utf-8"))))  # noqa: T201
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
