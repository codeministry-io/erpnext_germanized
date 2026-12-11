import pytest

from erp_germany_tools.distribution import (
	APP_INIT,
	APP_URL,
	app,
	app_version,
	check,
	prepared_release,
	python_version,
)
from erp_germany_tools.tags import parse_release

CHANGELOG = """\
# Changelog

## Unveröffentlicht

## [16.61.0-29] - 2026-12-11

### Geändert

- something

## [16.61.0-28] - 2026-12-03
"""


def test_the_app_lives_in_its_folder_of_this_repository():
	assert str(APP_INIT) == "erp_germany/erp_germany/__init__.py"
	assert APP_URL == "https://github.com/encircle360-oss/erp-germany/tree/main/erp_germany"


def test_the_app_is_described_like_an_app_of_apps_json():
	described = app("16.61.0.29")
	assert (described.name, described.url, described.tag) == ("erp_germany", APP_URL, "16.61.0.29")


def test_a_release_carries_the_app_in_a_version_pip_accepts():
	assert python_version(parse_release("v16.61.0-29")) == "16.61.0.29"
	assert python_version(parse_release("v17.0.0-1")) == "17.0.0.1"


def test_app_version_reads_the_version_of_the_package(tmp_path):
	init = tmp_path / "__init__.py"
	init.write_text('"""The app."""\n\n__version__ = "16.61.0.29"\n', encoding="utf-8")
	assert app_version(init) == "16.61.0.29"


def test_app_version_needs_exactly_one_version(tmp_path):
	init = tmp_path / "__init__.py"
	init.write_text("VERSION = 1\n", encoding="utf-8")
	with pytest.raises(ValueError, match=r"has no line __version__ = \"…\""):
		app_version(init)
	init.write_text('__version__ = "1.0.0"\n__version__ = "1.0.1"\n', encoding="utf-8")
	with pytest.raises(ValueError, match="sets __version__ more than once"):
		app_version(init)


def test_the_prepared_release_is_the_newest_section_of_the_changelog():
	assert prepared_release(CHANGELOG) == "16.61.0-29"
	with pytest.raises(ValueError, match=r"CHANGELOG\.md has no section of a release"):
		prepared_release("# Changelog\n\n## Unveröffentlicht\n")


def test_a_release_with_the_version_of_the_app_and_a_section_in_the_changelog_has_no_problems():
	assert check("v16.61.0-29", "16.61.0.29", CHANGELOG) == []
	assert check("v16.61.0-28", "16.61.0.28", CHANGELOG) == []


def test_a_release_needs_the_app_in_its_version():
	assert check("v16.61.0-29", "16.61.0.28", CHANGELOG) == [
		"the app erp_germany has the version 16.61.0.28, the release v16.61.0-29 needs 16.61.0.29 "
		"in erp_germany/erp_germany/__init__.py"
	]


def test_a_release_needs_its_section_in_the_changelog():
	assert check("v16.61.0-30", "16.61.0.30", CHANGELOG) == [
		"CHANGELOG.md has no section ## [16.61.0-30] for the release v16.61.0-30"
	]


def test_a_tag_that_is_no_release_is_left_to_the_check_of_the_tag():
	assert check("v16.61.0", "16.61.0.29", CHANGELOG) == []
