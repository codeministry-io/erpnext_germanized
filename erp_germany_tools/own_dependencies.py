"""The Python packages the apps of OWN_APPS require, for a layer of the image of their own.

`bench get-app` installs an app together with the requirements in `[project] dependencies` of its pyproject.toml.
The image installs these requirements of all apps of OWN_APPS before the apps, in a layer that BuildKit caches on
the list this module prints: a release of an own app with the same requirements leaves that layer as it is, and
sites pull only the layer with the code and assets of the apps.
"""

import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path


def dependencies(pyproject: str) -> list[str]:
	"""The dependencies of the project in the text of a pyproject.toml, as written there; the list may be empty."""
	try:
		project = tomllib.loads(pyproject).get("project", {})
	except tomllib.TOMLDecodeError as error:
		raise ValueError(f"the pyproject.toml cannot be read: {error}") from error
	found = project.get("dependencies")
	if not isinstance(found, list) or not all(
		isinstance(requirement, str) and requirement.strip() for requirement in found
	):
		raise ValueError("the pyproject.toml has no list of dependencies in [project]")
	return found


def requirements(pyprojects: Sequence[str]) -> list[str]:
	"""The requirements of all projects, each once and sorted, so that the list does not depend on their order."""
	return sorted({requirement for pyproject in pyprojects for requirement in dependencies(pyproject)})


def main(argv: Sequence[str]) -> int:
	"""Print the requirements of the pyproject.toml files of the arguments, one per line, nothing for none.

	The image build runs this module on its own, `python -m erp_germany_tools.own_dependencies PYPROJECT...`, so
	that the step depends on this file only and not on every tool of the package.
	"""
	if not argv:
		print("usage: python -m erp_germany_tools.own_dependencies PYPROJECT...", file=sys.stderr)  # noqa: T201
		return 1
	found = requirements([Path(path).read_text(encoding="utf-8") for path in argv])
	if found:
		print("\n".join(found))  # noqa: T201
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
