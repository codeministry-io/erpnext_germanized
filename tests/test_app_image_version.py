"""Where the app erp_germany finds the version of the image it runs in: the environment variable that the Containerfile
sets from the build argument VERSION, the same value as the label org.opencontainers.image.version."""

import re

from app_markup import ROOT
from erp_germany import __version__
from erp_germany.image import ENVIRONMENT, version
from erp_germany_tools.distribution import prepared_release, python_version
from erp_germany_tools.tags import parse_release


def test_reads_the_version_of_the_image_without_the_v_of_the_git_tag():
	assert ENVIRONMENT == "ERP_GERMANY_VERSION"
	assert version({ENVIRONMENT: "v16.61.0-29"}) == "16.61.0-29"
	assert version({ENVIRONMENT: "16.61.0-29"}) == "16.61.0-29"
	assert version({ENVIRONMENT: " v16.61.0-28-3-g0123abc\n"}) == "16.61.0-28-3-g0123abc"
	assert version({ENVIRONMENT: "dev"}) == "dev"


def test_has_no_version_outside_an_image():
	assert version({}) is None
	assert version({ENVIRONMENT: ""}) is None
	assert version({ENVIRONMENT: "  "}) is None
	assert version({ENVIRONMENT: "v"}) is None


def test_reads_the_environment_of_the_process_by_default(monkeypatch):
	monkeypatch.setenv(ENVIRONMENT, "v16.62.0-1")
	assert version() == "16.62.0-1"
	monkeypatch.delenv(ENVIRONMENT)
	assert version() is None


def test_the_containerfile_sets_the_variable_from_the_version_of_the_label():
	text = (ROOT / "Containerfile").read_text(encoding="utf-8")
	assert re.search(rf"^ENV {ENVIRONMENT}=\$\{{VERSION\}}$", text, re.MULTILINE)
	assert 'org.opencontainers.image.version="${VERSION}"' in text
	# After the last RUN, so that a new version changes no layer.
	last_run = max(match.start() for match in re.finditer(r"^RUN ", text, re.MULTILINE))
	assert text.index(f"ENV {ENVIRONMENT}=") > last_run


def test_the_app_has_the_version_of_the_release_the_changelog_prepares():
	changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
	assert __version__ == python_version(parse_release(f"v{prepared_release(changelog)}"))
