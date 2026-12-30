"""The app erp_germany of this repository and how its version follows the releases of the image.

The image builds the app from the build context, the repository root with its pyproject.toml and package erp_germany/, not from apps.json. A release
v<erpnext>-<revision> carries it in the version <erpnext>.<revision>, such as 16.61.0.29 for v16.61.0-29: a
version that pip accepts and that orders like the releases. Until a release is tagged, the app has the version of
the release that the changelog prepares, its newest section.
"""

import re
from pathlib import Path

from erp_germany_tools.apps import App
from erp_germany_tools.tags import Release, parse_release

APP_INIT = Path("erp_germany") / "__init__.py"
APP_URL = "https://github.com/encircle360-oss/erp-germany/tree/main/erp_germany"
CHANGELOG = Path("CHANGELOG.md")

_VERSION = re.compile(r'^__version__ = "(?P<version>[^"]+)"$', re.MULTILINE)
_SECTION = re.compile(r"^## \[(?P<version>[^\]]+)\]", re.MULTILINE)


def app(version: str) -> App:
	"""The app described like an app of apps.json, with its version where an app has its tag."""
	return App(APP_URL, version)


def app_version(path: Path = APP_INIT) -> str:
	"""The version of the app, the value of __version__ in its package."""
	found = _VERSION.findall(path.read_text(encoding="utf-8"))
	if not found:
		raise ValueError(f'{path} has no line __version__ = "…"')
	if len(found) > 1:
		raise ValueError(f"{path} sets __version__ more than once")
	return found[0]


def python_version(release: Release) -> str:
	"""The version of the app in a release: 16.61.0.29 for v16.61.0-29."""
	return f"{release.erpnext}.{release.revision}"


def prepared_release(changelog: str) -> str:
	"""The release of the newest section of the changelog, such as 16.61.0-29."""
	found = _SECTION.search(changelog)
	if found is None:
		raise ValueError("CHANGELOG.md has no section of a release like ## [16.60.0-1]")
	return found["version"]


def check(tag: str, version: str, changelog: str) -> list[str]:
	"""The problems of a release tag with the app and the changelog: the app has the version of the release, and the
	changelog has a section for it. A tag that is no release has none here; the check of the tag reports it."""
	try:
		release = parse_release(tag)
	except ValueError:
		return []
	problems = []
	expected = python_version(release)
	if version != expected:
		problems.append(
			f"the app erp_germany has the version {version}, the release {tag} needs {expected} in {APP_INIT}"
		)
	name = tag.removeprefix("v")
	if name not in (found["version"] for found in _SECTION.finditer(changelog)):
		problems.append(f"CHANGELOG.md has no section ## [{name}] for the release {tag}")
	return problems
