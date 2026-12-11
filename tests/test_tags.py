import pytest

from germanized.apps import App
from germanized.tags import (
	FORMER_IMAGE,
	IMAGE,
	IMAGES,
	Release,
	image_tags,
	parse_release,
	published_tags,
	release_check,
	releases,
)

SHA = "0123456789abcdef0123456789abcdef01234567"
APPS = (
	App("https://github.com/frappe/erpnext", "v16.60.0"),
	App("https://github.com/frappe/hrms", "v16.60.0"),
)


def test_the_image_lives_in_the_github_container_registry():
	assert IMAGE == "ghcr.io/encircle360-oss/erp-germany"


def test_the_image_is_also_published_under_its_former_name():
	assert FORMER_IMAGE == "ghcr.io/encircle360-oss/erpnext_germanized"
	assert IMAGES == (IMAGE, FORMER_IMAGE)


def test_every_name_of_the_image_gets_the_same_tags_the_current_name_first():
	assert published_tags("refs/tags/v16.60.0-1", SHA, iter(("v16.60.0-1",))) == (
		"ghcr.io/encircle360-oss/erp-germany:16.60.0-1",
		"ghcr.io/encircle360-oss/erp-germany:16.60.0",
		"ghcr.io/encircle360-oss/erp-germany:16",
		"ghcr.io/encircle360-oss/erp-germany:latest",
		"ghcr.io/encircle360-oss/erpnext_germanized:16.60.0-1",
		"ghcr.io/encircle360-oss/erpnext_germanized:16.60.0",
		"ghcr.io/encircle360-oss/erpnext_germanized:16",
		"ghcr.io/encircle360-oss/erpnext_germanized:latest",
	)


def test_the_moving_tags_stay_with_newer_releases_under_every_name():
	# The release tags may come as an iterator that runs once; both names have to see them.
	assert published_tags("refs/tags/v16.60.0-1", SHA, iter(("v16.60.0-2",))) == (
		"ghcr.io/encircle360-oss/erp-germany:16.60.0-1",
		"ghcr.io/encircle360-oss/erpnext_germanized:16.60.0-1",
	)


def test_refs_that_are_not_pushed_get_no_tag_under_any_name():
	assert published_tags("refs/pull/7/merge", SHA) == ()


def test_main_gets_a_moving_tag_and_one_per_commit():
	assert image_tags("refs/heads/main", SHA) == (
		"ghcr.io/encircle360-oss/erp-germany:main",
		"ghcr.io/encircle360-oss/erp-germany:main-0123456",
	)


def test_a_release_gets_its_full_version_and_the_moving_tags():
	assert image_tags("refs/tags/v16.60.0-1", SHA) == (
		"ghcr.io/encircle360-oss/erp-germany:16.60.0-1",
		"ghcr.io/encircle360-oss/erp-germany:16.60.0",
		"ghcr.io/encircle360-oss/erp-germany:16",
		"ghcr.io/encircle360-oss/erp-germany:latest",
	)


def tags_of(tag: str, existing: tuple[str, ...]) -> tuple[str, ...]:
	return tuple(image.removeprefix(f"{IMAGE}:") for image in image_tags(f"refs/tags/{tag}", SHA, existing))


def test_the_newest_release_gets_every_moving_tag():
	existing = ("v16.59.0-1", "v16.59.0-2", "v16.60.0-1", "v16.60.0-2")
	assert tags_of("v16.60.0-2", existing) == ("16.60.0-2", "16.60.0", "16", "latest")


def test_a_release_gets_every_moving_tag_when_there_are_no_other_releases():
	assert tags_of("v16.60.0-1", ()) == ("16.60.0-1", "16.60.0", "16", "latest")


def test_an_older_revision_gets_no_moving_tag():
	existing = ("v16.60.0-1", "v16.60.0-2")
	assert tags_of("v16.60.0-1", existing) == ("16.60.0-1",)


def test_a_late_revision_of_an_older_erpnext_version_gets_only_the_tag_of_that_version():
	existing = ("v16.59.0-1", "v16.59.0-2", "v16.60.0-1")
	assert tags_of("v16.59.0-2", existing) == ("16.59.0-2", "16.59.0")


def test_the_newest_release_of_an_older_major_version_gets_its_major_tag_but_not_latest():
	existing = ("v16.60.0-1", "v16.61.0-1", "v17.0.0-1")
	assert tags_of("v16.61.0-1", existing) == ("16.61.0-1", "16.61.0", "16")


def test_releases_compare_by_number_not_by_text():
	assert tags_of("v16.10.0-1", ("v16.9.0-5",)) == ("16.10.0-1", "16.10.0", "16", "latest")
	assert tags_of("v16.9.0-6", ("v16.10.0-1",)) == ("16.9.0-6", "16.9.0")
	assert tags_of("v16.60.0-10", ("v16.60.0-9",)) == ("16.60.0-10", "16.60.0", "16", "latest")
	assert tags_of("v16.60.0-9", ("v16.60.0-10",)) == ("16.60.0-9",)


def test_existing_tags_that_are_no_releases_hold_no_moving_tag():
	existing = ("v16.61.0", "v17.0.0-0", "latest", "17", "nightly")
	assert tags_of("v16.60.0-1", existing) == ("16.60.0-1", "16.60.0", "16", "latest")


def test_main_does_not_depend_on_the_releases():
	assert image_tags("refs/heads/main", SHA, ("v99.0.0-1",)) == (
		"ghcr.io/encircle360-oss/erp-germany:main",
		"ghcr.io/encircle360-oss/erp-germany:main-0123456",
	)


def test_releases_are_the_git_tags_of_the_release_scheme_in_their_order():
	assert releases(["v16.60.0-2", "v16.60.0", "v16.59.0-1", "main"]) == (
		Release(erpnext="16.60.0", revision=2),
		Release(erpnext="16.59.0", revision=1),
	)


def test_the_tags_can_name_another_image():
	assert image_tags("refs/heads/main", SHA, image="ghcr.io/example/erpnext") == (
		"ghcr.io/example/erpnext:main",
		"ghcr.io/example/erpnext:main-0123456",
	)


@pytest.mark.parametrize(
	"ref",
	[
		"refs/heads/feature/build-and-tools",
		"refs/heads/mainline",
		"refs/pull/12/merge",
		"refs/tags/v16.60.0",
		"refs/tags/latest",
		"main",
	],
)
def test_other_refs_are_built_but_never_pushed(ref):
	assert image_tags(ref, SHA) == ()


@pytest.mark.parametrize("sha", ["", "012345", "0123456789ABCDEF0123456789ABCDEF01234567", "zzzzzzz"])
def test_main_needs_a_commit_sha(sha):
	with pytest.raises(ValueError, match="is not a commit SHA"):
		image_tags("refs/heads/main", sha)


def test_a_release_tag_is_the_erpnext_version_and_a_revision():
	assert parse_release("v16.60.0-1") == Release(erpnext="16.60.0", revision=1)
	assert parse_release("v16.60.0-12") == Release(erpnext="16.60.0", revision=12)


@pytest.mark.parametrize(
	"tag",
	[
		"v16.60.0",
		"16.60.0-1",
		"v16.60-1",
		"v16.60.0-0",
		"v16.60.0-01",
		"v16.60.0-1-rc1",
		"refs/tags/v16.60.0-1",
	],
)
def test_other_tags_are_no_releases(tag):
	with pytest.raises(
		ValueError, match=r"is not a release tag like v16\.60\.0-1 \(the revision starts at 1\)"
	):
		parse_release(tag)


def test_a_release_names_the_erpnext_version_of_apps_json():
	assert release_check("v16.60.0-1", APPS) == []
	assert release_check("v16.60.0-3", APPS) == []


def test_a_release_of_another_erpnext_version_is_refused():
	assert release_check("v16.59.0-1", APPS) == [
		"the release v16.59.0-1 names ERPNext 16.59.0, but apps.json pins v16.60.0"
	]


def test_a_malformed_release_tag_is_refused():
	assert release_check("v16.60.0-0", APPS) == [
		"'v16.60.0-0' is not a release tag like v16.60.0-1 (the revision starts at 1)"
	]


def test_a_release_needs_erpnext_in_apps_json():
	assert release_check("v16.60.0-1", APPS[1:]) == ["apps.json has no app https://github.com/frappe/erpnext"]


def test_a_release_takes_a_fork_tag():
	fork = App("https://github.com/encircle360-oss/erpnext_germany", "v16.2.2-encircle360.4")
	assert release_check("v16.60.0-1", (*APPS, fork)) == []


def test_a_release_refuses_an_app_on_a_branch():
	branch = App("https://github.com/encircle360-oss/briefbote", "main")
	assert release_check("v16.60.0-1", (*APPS, branch)) == [
		"briefbote is pinned to the branch main, not to a release; "
		"python -m germanized bump --write moves it to its newest release"
	]
