import io
import json
import runpy
import sys
import urllib.request
from pathlib import Path

import pytest

from erp_germany_tools.__main__ import main

APPS_JSON = (
	"[\n"
	'  {\n    "url": "https://github.com/frappe/erpnext",\n    "branch": "v16.60.0"\n  },\n'
	'  {\n    "url": "https://github.com/frappe/hrms",\n    "branch": "v16.59.0"\n  },\n'
	'  {\n    "url": "https://github.com/encircle360-oss/steuerbote",\n    "branch": "v0.1.1"\n  }\n'
	"]\n"
)
CONTAINERFILE = """\
ARG PYTHON_VERSION=3.14
ARG DEBIAN_BASE=trixie
FROM python:3.14-slim-trixie AS base
ARG WKHTMLTOPDF_VERSION=0.12.6.1-3
ARG WKHTMLTOPDF_DISTRO=bookworm
ARG INSTALL_CHROMIUM=true
ARG NODE_VERSION=24
FROM base AS builder
ARG FRAPPE_BRANCH=v16.60.2
ARG FRAPPE_PATH=https://github.com/frappe/frappe
"""
README = """\
# ERP-Germany

## Enthaltene Apps

| App | Version | Zweck | Lizenz |
|---|---|---|---|
| [frappe](https://github.com/frappe/frappe) | v16.60.2 | Framework | MIT |
| [erpnext](https://github.com/frappe/erpnext) | v16.60.0 | ERP | GPL-3.0 |
| [hrms](https://github.com/frappe/hrms) | v16.59.0 | Personal | GPL-3.0 |
| [steuerbote](https://github.com/encircle360-oss/steuerbote) | v0.1.1 | ELSTER | AGPL-3.0 |
| [erp_germany](https://github.com/encircle360-oss/erp-germany/tree/main/erp_germany) | 16.60.0.1 | ERP-Germany | Apache-2.0 |

## Schnellstart
"""
APP_INIT = '"""The app."""\n\n__version__ = "16.60.0.1"\n'
CHANGELOG = "# Changelog\n\n## Unveröffentlicht\n\n## [16.60.0-1] - 2026-11-20\n"
SHA = "0123456789abcdef0123456789abcdef01234567"
IMAGE = "ghcr.io/encircle360-oss/erp-germany"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	(tmp_path / "apps.json").write_text(APPS_JSON, encoding="utf-8")
	(tmp_path / "Containerfile").write_text(CONTAINERFILE, encoding="utf-8")
	(tmp_path / "README.md").write_text(README, encoding="utf-8")
	(tmp_path / "erp_germany").mkdir(parents=True)
	(tmp_path / "erp_germany" / "__init__.py").write_text(APP_INIT, encoding="utf-8")
	(tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
	monkeypatch.chdir(tmp_path)
	return tmp_path


def release(tag: str) -> dict:
	return {"tag_name": tag, "prerelease": False, "draft": False}


class FakeReleases:
	"""Stands in for urllib.request.urlopen and answers the release lists of the GitHub API."""

	def __init__(self, releases: dict[str, list[dict]]):
		self.releases = releases

	def __call__(self, request: urllib.request.Request, timeout: float) -> io.BytesIO:
		owner_repo = request.full_url.removeprefix("https://api.github.com/repos/").removesuffix(
			"/releases?per_page=30"
		)
		return io.BytesIO(json.dumps(self.releases[owner_repo]).encode())


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> None:
	releases = {
		"frappe/frappe": [release("v16.61.0"), release("v16.60.2")],
		"frappe/erpnext": [release("v16.60.0")],
		"frappe/hrms": [release("v16.60.0"), release("v16.59.0")],
		"encircle360-oss/steuerbote": [],
	}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))


def test_validate_accepts_valid_apps(repo, capsys):
	assert main(["validate"]) == 0
	assert capsys.readouterr().out == "apps.json is valid: 3 apps on Frappe v16.60.2\n"


def test_validate_lists_every_problem(repo, capsys):
	(repo / "apps.json").write_text(
		'[{"url": "https://github.com/frappe/hrms/", "branch": "version-16"}]', encoding="utf-8"
	)
	assert main(["validate"]) == 1
	assert capsys.readouterr().err == (
		"apps.json breaks the rules of the image:\n"
		"- the first app must be https://github.com/frappe/erpnext, not https://github.com/frappe/hrms/\n"
		"- https://github.com/frappe/hrms/: not a repository url like https://github.com/<owner>/<repo>\n"
		"- https://github.com/frappe/hrms/: 'version-16' is not a release tag like v16.60.0\n"
	)


def test_an_unreadable_file_is_an_error(repo, capsys):
	(repo / "apps.json").write_text("[", encoding="utf-8")
	assert main(["validate"]) == 1
	assert capsys.readouterr().err.startswith("error: apps.json is not valid JSON")
	(repo / "apps.json").write_text(APPS_JSON, encoding="utf-8")
	(repo / "Containerfile").unlink()
	assert main(["validate"]) == 1
	assert "No such file or directory: 'Containerfile'" in capsys.readouterr().err


def test_tags_prints_the_tags_of_main_separated_by_commas(repo, capsys):
	assert main(["tags", "--ref", "refs/heads/main", "--sha", SHA]) == 0
	assert capsys.readouterr().out == f"{IMAGE}:main,{IMAGE}:main-0123456\n"


def test_tags_prints_the_tags_of_a_release(repo, capsys):
	assert main(["tags", "--ref", "refs/tags/v16.60.0-2", "--sha", SHA]) == 0
	assert capsys.readouterr().out == f"{IMAGE}:16.60.0-2,{IMAGE}:16.60.0,{IMAGE}:16,{IMAGE}:latest\n"


def test_tags_leaves_the_moving_tags_to_newer_releases(repo, capsys):
	existing = "v16.59.0-1\nv16.59.0-2\nv16.60.0-1\n"
	assert main(["tags", "--ref", "refs/tags/v16.59.0-2", "--sha", SHA, "--existing", existing]) == 0
	assert capsys.readouterr().out == f"{IMAGE}:16.59.0-2,{IMAGE}:16.59.0\n"


def test_tags_takes_the_existing_release_tags_separated_by_commas(repo, capsys):
	existing = "v16.60.0-1,v16.60.0-2"
	assert main(["tags", "--ref", "refs/tags/v16.60.0-2", "--sha", SHA, "--existing", existing]) == 0
	assert capsys.readouterr().out == f"{IMAGE}:16.60.0-2,{IMAGE}:16.60.0,{IMAGE}:16,{IMAGE}:latest\n"


def test_tags_prints_an_empty_line_for_refs_that_are_not_pushed(repo, capsys):
	assert main(["tags", "--ref", "refs/pull/7/merge", "--sha", SHA]) == 0
	assert capsys.readouterr().out == "\n"


def test_tags_refuses_a_malformed_sha(repo, capsys):
	assert main(["tags", "--ref", "refs/heads/main", "--sha", "HEAD"]) == 1
	assert capsys.readouterr().err == "error: 'HEAD' is not a commit SHA\n"


def test_release_check_accepts_a_release_of_the_pinned_erpnext(repo, capsys):
	assert main(["release-check", "--ref", "refs/tags/v16.60.0-1"]) == 0
	assert capsys.readouterr().out == "v16.60.0-1 is a release of ERPNext v16.60.0 as apps.json pins it\n"


def test_release_check_refuses_another_erpnext_version(repo, capsys):
	(repo / "erp_germany" / "__init__.py").write_text(
		APP_INIT.replace("16.60.0.1", "16.61.0.1"), encoding="utf-8"
	)
	(repo / "CHANGELOG.md").write_text(CHANGELOG.replace("16.60.0-1", "16.61.0-1"), encoding="utf-8")
	assert main(["release-check", "--ref", "refs/tags/v16.61.0-1"]) == 1
	assert capsys.readouterr().err == (
		"refs/tags/v16.61.0-1 cannot be released:\n"
		"- the release v16.61.0-1 names ERPNext 16.61.0, but apps.json pins v16.60.0\n"
	)


def test_release_check_refuses_a_release_without_the_app_in_its_version_or_a_section_in_the_changelog(
	repo, capsys
):
	(repo / "erp_germany" / "__init__.py").write_text(
		APP_INIT.replace("16.60.0.1", "16.60.0.2"), encoding="utf-8"
	)
	(repo / "CHANGELOG.md").write_text(CHANGELOG.replace("16.60.0-1", "16.60.0-2"), encoding="utf-8")
	assert main(["release-check", "--ref", "refs/tags/v16.60.0-1"]) == 1
	assert capsys.readouterr().err == (
		"refs/tags/v16.60.0-1 cannot be released:\n"
		"- the app erp_germany has the version 16.60.0.2, the release v16.60.0-1 needs 16.60.0.1 "
		"in erp_germany/__init__.py\n"
		"- CHANGELOG.md has no section ## [16.60.0-1] for the release v16.60.0-1\n"
	)


def test_release_check_needs_a_tag_ref(repo, capsys):
	assert main(["release-check", "--ref", "refs/heads/main"]) == 1
	assert capsys.readouterr().err == "error: refs/heads/main is not a tag ref like refs/tags/v16.60.0-1\n"


def test_summary_describes_the_build_with_its_tags(repo, capsys):
	assert main(["summary", "--tags", f"{IMAGE}:main,{IMAGE}:main-0123456"]) == 0
	out = capsys.readouterr().out
	assert out.startswith("### Apps\n\n| App | Version |\n| --- | --- |\n")
	assert "| [hrms](https://github.com/frappe/hrms) | `v16.59.0` |\n" in out
	assert "| `NODE_VERSION` | `24` |\n" in out
	assert out.endswith(f"### Image tags\n\n- `{IMAGE}:main`\n- `{IMAGE}:main-0123456`\n")


def test_summary_accepts_tags_on_separate_lines(repo, capsys):
	assert main(["summary", "--tags", f"{IMAGE}:main\n{IMAGE}:main-0123456\n"]) == 0
	assert capsys.readouterr().out.endswith(f"- `{IMAGE}:main`\n- `{IMAGE}:main-0123456`\n")


def test_summary_without_tags_says_that_nothing_is_pushed(repo, capsys):
	assert main(["summary"]) == 0
	assert capsys.readouterr().out.endswith("None: this build is not pushed.\n")


def test_check_versions_prints_the_table(repo, github, capsys):
	assert main(["check-versions"]) == 0
	assert capsys.readouterr().out == (
		"| App | Pinned | Latest | Status |\n"
		"| --- | --- | --- | --- |\n"
		"| frappe | v16.60.2 | v16.61.0 | update available |\n"
		"| erpnext | v16.60.0 | v16.60.0 | up to date |\n"
		"| hrms | v16.59.0 | v16.60.0 | update available |\n"
		"| steuerbote | v0.1.1 | none | no release on major version 0 |\n"
	)


def test_check_versions_needs_valid_apps(repo, github, capsys):
	(repo / "apps.json").write_text("[]", encoding="utf-8")
	assert main(["check-versions"]) == 1
	assert (
		capsys.readouterr().err == "error: apps.json breaks the rules of the image: apps.json lists no apps\n"
	)


def test_bump_without_write_only_shows_the_changes(repo, github, capsys):
	assert main(["bump"]) == 0
	assert capsys.readouterr().out == (
		"frappe: v16.60.2 -> v16.61.0\n"
		"hrms: v16.59.0 -> v16.60.0\n"
		"nothing written: pass --write to change apps.json and the Containerfile\n"
	)
	assert (repo / "apps.json").read_text(encoding="utf-8") == APPS_JSON
	assert (repo / "Containerfile").read_text(encoding="utf-8") == CONTAINERFILE


def test_bump_write_moves_the_pins(repo, github, capsys):
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out.endswith("wrote apps.json and the Containerfile\n")
	assert (repo / "apps.json").read_text(encoding="utf-8") == APPS_JSON.replace("v16.59.0", "v16.60.0")
	assert (repo / "Containerfile").read_text(encoding="utf-8") == CONTAINERFILE.replace(
		"FRAPPE_BRANCH=v16.60.2", "FRAPPE_BRANCH=v16.61.0"
	)


def test_bump_write_touches_only_the_files_that_change(repo, monkeypatch, capsys):
	releases = {"frappe/frappe": [release("v16.60.2")], "frappe/hrms": [release("v16.60.0")]}
	releases |= {"frappe/erpnext": [], "encircle360-oss/steuerbote": []}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out == "hrms: v16.59.0 -> v16.60.0\nwrote apps.json\n"
	assert (repo / "Containerfile").read_text(encoding="utf-8") == CONTAINERFILE

	(repo / "apps.json").write_text(APPS_JSON, encoding="utf-8")
	releases |= {"frappe/frappe": [release("v16.61.0")], "frappe/hrms": []}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out == "frappe: v16.60.2 -> v16.61.0\nwrote the Containerfile\n"
	assert (repo / "apps.json").read_text(encoding="utf-8") == APPS_JSON


def test_bump_says_when_every_pin_is_current(repo, monkeypatch, capsys):
	releases = {
		"frappe/frappe": [],
		"frappe/erpnext": [],
		"frappe/hrms": [],
		"encircle360-oss/steuerbote": [],
	}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out == "every pin is on the newest release of its major version\n"


def test_readme_check_accepts_a_table_in_step(repo, capsys):
	assert main(["readme", "--check"]) == 0
	assert capsys.readouterr().out == (
		"README.md lists frappe and the 3 apps with their pinned versions, and erp_germany 16.60.0.1\n"
	)


def test_readme_check_lists_the_differences(repo, capsys):
	(repo / "README.md").write_text(README.replace("| v16.59.0 |", "| v16.58.0 |"), encoding="utf-8")
	assert main(["readme", "--check"]) == 1
	assert capsys.readouterr().err == (
		"README.md is not in step with the pins:\n"
		"- README.md line 9: hrms has the version 'v16.58.0', apps.json pins v16.59.0\n"
	)


def test_readme_write_updates_the_versions(repo, capsys):
	(repo / "README.md").write_text(README.replace("| v16.59.0 |", "| v16.58.0 |"), encoding="utf-8")
	assert main(["readme", "--write"]) == 0
	assert capsys.readouterr().out == "README.md: updated the versions of the app table\n"
	assert (repo / "README.md").read_text(encoding="utf-8") == README
	assert main(["readme", "--write"]) == 0
	assert capsys.readouterr().out == "README.md: the versions of the app table are up to date\n"


def test_readme_write_updates_the_version_of_the_app_of_this_repository(repo, capsys):
	(repo / "README.md").write_text(README.replace("| 16.60.0.1 |", "| 16.59.0.1 |"), encoding="utf-8")
	assert main(["readme", "--check"]) == 1
	assert "erp_germany has the version '16.59.0.1', erp_germany/__init__.py has 16.60.0.1" in (
		capsys.readouterr().err
	)
	assert main(["readme", "--write"]) == 0
	assert (repo / "README.md").read_text(encoding="utf-8") == README


def test_readme_needs_check_or_write(repo, capsys):
	assert main(["readme"]) == 1
	assert "one of the arguments --check --write is required" in capsys.readouterr().err
	assert main(["readme", "--check", "--write"]) == 1
	assert "not allowed with argument" in capsys.readouterr().err


def test_prune_node_modules_reports_each_app(tmp_path, capsys):
	app = tmp_path / "apps" / "hrms"
	(app / "frontend" / "node_modules" / "vite").mkdir(parents=True)
	assert main(["prune-node-modules", str(tmp_path)]) == 0
	assert capsys.readouterr().out == (
		"hrms: kept 0 of 0 packages in node_modules, removed 1 node_modules of sub projects\n"
	)
	assert not (app / "frontend" / "node_modules").exists()


def test_prune_node_modules_needs_a_bench(tmp_path, capsys):
	assert main(["prune-node-modules", str(tmp_path)]) == 1
	assert capsys.readouterr().err == f"error: {tmp_path} has no apps directory\n"


def test_split_apps_writes_core_and_own(repo, capsys):
	assert main(["split-apps", "--out", "lists"]) == 0
	assert capsys.readouterr().out == "core.json: erpnext, hrms\nown.json: steuerbote\n"
	core = json.loads((repo / "lists" / "core.json").read_text(encoding="utf-8"))
	own = json.loads((repo / "lists" / "own.json").read_text(encoding="utf-8"))
	assert [entry["url"] for entry in core] == [
		"https://github.com/frappe/erpnext",
		"https://github.com/frappe/hrms",
	]
	assert own == [{"url": "https://github.com/encircle360-oss/steuerbote", "branch": "v0.1.1"}]


def test_split_apps_writes_an_empty_own_json_without_own_apps(repo, capsys):
	(repo / "apps.json").write_text(
		'[{"url": "https://github.com/frappe/erpnext", "branch": "v16.60.0"}]', encoding="utf-8"
	)
	assert main(["split-apps", "--out", "lists"]) == 0
	assert capsys.readouterr().out == "core.json: erpnext\nown.json: no app\n"
	assert (repo / "lists" / "own.json").read_text(encoding="utf-8") == "[]\n"


def test_bench_delta_copies_the_difference_and_lists_what_is_removed(tmp_path, capsys):
	base, full = tmp_path / "core", tmp_path / "full"
	for tree in (base, full):
		(tree / "sites").mkdir(parents=True)
		(tree / "sites" / "apps.txt").write_text("frappe\n", encoding="utf-8")
	(full / "sites" / "apps.txt").write_text("frappe\nbankbote\n", encoding="utf-8")
	(full / "apps" / "bankbote").mkdir(parents=True)
	(base / "sites" / "old.txt").write_text("", encoding="utf-8")
	assert main(["bench-delta", str(base), str(full), str(tmp_path / "own")]) == 0
	assert capsys.readouterr().out == (
		f"{full} against {base}: 2 added, 1 changed, 1 removed, 0.0 MB of files\n"
		"changed: sites/apps.txt\n"
		"removed: sites/old.txt\n"
	)
	assert (tmp_path / "own" / "bench" / "apps" / "bankbote").is_dir()
	assert (tmp_path / "own" / "removed").read_text(encoding="utf-8") == "sites/old.txt\n"


def test_bench_delta_writes_an_empty_list_when_nothing_is_removed(tmp_path, capsys):
	(tmp_path / "core").mkdir()
	(tmp_path / "full").mkdir()
	assert main(["bench-delta", str(tmp_path / "core"), str(tmp_path / "full"), str(tmp_path / "own")]) == 0
	assert (tmp_path / "own" / "removed").read_text(encoding="utf-8") == ""


def oci_layout(directory: Path, layers: list[tuple[str, int]]) -> Path:
	(directory / "blobs" / "sha256").mkdir(parents=True)
	manifest = json.dumps({"layers": [{"digest": digest, "size": size} for digest, size in layers]})
	(directory / "blobs" / "sha256" / "m").write_text(manifest, encoding="utf-8")
	index = {"manifests": [{"digest": "sha256:m", "platform": {"os": "linux", "architecture": "amd64"}}]}
	(directory / "index.json").write_text(json.dumps(index), encoding="utf-8")
	return directory


def test_layer_diff_passes_within_the_limit(tmp_path, capsys):
	before = oci_layout(
		tmp_path / "a", [("sha256:" + "a" * 64, 900_000_000), ("sha256:" + "b" * 64, 1_000_000)]
	)
	after = oci_layout(
		tmp_path / "b", [("sha256:" + "a" * 64, 900_000_000), ("sha256:" + "c" * 64, 2_000_000)]
	)
	assert main(["layer-diff", str(before), str(after), "--limit-mb", "60"]) == 0
	out = capsys.readouterr().out
	assert "| 2 | `cccccccccccc` | 2.0 MB | no |\n" in out
	assert out.endswith(f"1 of 2 layers of {after} are not in {before}: 2.0 MB to pull, the limit is 60 MB\n")


def test_layer_diff_fails_above_the_limit(tmp_path, capsys):
	before = oci_layout(tmp_path / "a", [("sha256:" + "a" * 64, 900_000_000)])
	after = oci_layout(tmp_path / "b", [("sha256:" + "c" * 64, 60_000_001)])
	assert main(["layer-diff", str(before), str(after), "--limit-mb", "60"]) == 1
	assert capsys.readouterr().err == (
		f"{after} changes more layers than the limit allows:\n- 60000001 bytes to pull\n"
	)


def test_pin_previous_moves_one_own_app_back(repo, monkeypatch, capsys):
	releases = {"encircle360-oss/steuerbote": [release("v0.1.1"), release("v0.1.0")]}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	assert main(["pin-previous", "steuerbote"]) == 0
	assert capsys.readouterr().out == "steuerbote: v0.1.1 -> v0.1.0\n"
	assert (repo / "apps.json").read_text(encoding="utf-8") == APPS_JSON.replace("v0.1.1", "v0.1.0")


def test_pin_previous_moves_a_provisional_pin_to_the_newest_release(repo, monkeypatch, capsys):
	(repo / "apps.json").write_text(APPS_JSON.replace("v0.1.1", "release/0.2.0"), encoding="utf-8")
	releases = {"encircle360-oss/steuerbote": [release("v0.1.1"), release("v0.1.0")]}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	assert main(["pin-previous", "steuerbote"]) == 0
	assert capsys.readouterr().out == "steuerbote: release/0.2.0 -> v0.1.1\n"
	assert (repo / "apps.json").read_text(encoding="utf-8") == APPS_JSON


def test_pin_previous_of_a_provisional_pin_needs_a_release(repo, github, capsys):
	(repo / "apps.json").write_text(APPS_JSON.replace("v0.1.1", "release/0.2.0"), encoding="utf-8")
	assert main(["pin-previous", "steuerbote"]) == 1
	assert (
		capsys.readouterr().err == "error: encircle360-oss/steuerbote has no release before release/0.2.0\n"
	)


@pytest.mark.parametrize("app", ["hrms", "bankbote"])
def test_pin_previous_takes_only_an_own_app_of_apps_json(repo, app, capsys):
	assert main(["pin-previous", app]) == 1
	assert capsys.readouterr().err == f"error: {app} is no app of OWN_APPS in apps.json\n"


def test_pin_previous_needs_a_previous_release(repo, github, capsys):
	assert main(["pin-previous", "steuerbote"]) == 1
	assert capsys.readouterr().err == "error: encircle360-oss/steuerbote has no release before v0.1.1\n"


def test_superseded_proposals_prints_the_older_proposals_one_per_line(repo, monkeypatch, capsys):
	pulls = [
		{
			"number": number,
			"headRefName": f"update/apps-{date}",
			"baseRefName": "main",
			"isCrossRepository": False,
		}
		for number, date in ((84, "20261207"), (96, "20261214"), (65, "20261130"))
	]
	monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(pulls)))
	assert main(["superseded-proposals", "--current", "96"]) == 0
	assert capsys.readouterr().out == "65\n84\n"


def test_superseded_proposals_prints_nothing_when_nothing_is_superseded(repo, monkeypatch, capsys):
	monkeypatch.setattr(sys, "stdin", io.StringIO("[]"))
	assert main(["superseded-proposals", "--current", "96"]) == 0
	assert capsys.readouterr().out == ""


def test_superseded_proposals_refuses_a_list_it_cannot_read(repo, monkeypatch, capsys):
	monkeypatch.setattr(sys, "stdin", io.StringIO("{}"))
	assert main(["superseded-proposals", "--current", "96"]) == 1
	assert capsys.readouterr().err == "error: the pull requests are no JSON list\n"


def test_a_command_is_required(repo, capsys):
	assert main([]) == 1
	err = capsys.readouterr().err
	assert err.startswith("usage: python -m erp_germany_tools")
	assert "the following arguments are required: command" in err


def test_usage_errors_exit_with_one(repo, capsys):
	assert main(["tags", "--ref", "refs/heads/main"]) == 1
	assert "the following arguments are required: --sha" in capsys.readouterr().err


def test_the_package_runs_as_a_module(repo, monkeypatch, capsys):
	monkeypatch.setattr(sys, "argv", ["python -m erp_germany_tools", "validate"])
	# The tests import erp_germany_tools.__main__ already; runpy has to execute it afresh.
	monkeypatch.delitem(sys.modules, "erp_germany_tools.__main__")
	with pytest.raises(SystemExit) as exit_info:
		runpy.run_module("erp_germany_tools", run_name="__main__")
	assert exit_info.value.code == 0
	assert capsys.readouterr().out.startswith("apps.json is valid")


# The fork comes before the apps of OWN_APPS, which come after every other app.
FORK_AND_BRANCH = APPS_JSON.replace(
	'  {\n    "url": "https://github.com/encircle360-oss/steuerbote"',
	'  {\n    "url": "https://github.com/encircle360-oss/erpnext_germany",\n'
	'    "branch": "v16.2.2-encircle360.4"\n  },\n'
	'  {\n    "url": "https://github.com/encircle360-oss/briefbote",\n    "branch": "main"\n  },\n'
	'  {\n    "url": "https://github.com/encircle360-oss/steuerbote"',
)
FORK_NOTE = (
	"erpnext_germany: v16.2.2-encircle360.4 of the fork encircle360-oss/erpnext_germany, "
	"based on v16.2.2 of alyf-de/erpnext_germany"
)


@pytest.fixture
def fork_and_branch(repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	(repo / "apps.json").write_text(FORK_AND_BRANCH, encoding="utf-8")
	releases = {
		"frappe/frappe": [release("v16.60.2")],
		"frappe/erpnext": [release("v16.60.0")],
		"frappe/hrms": [release("v16.59.0")],
		"encircle360-oss/steuerbote": [release("v0.1.1")],
		"alyf-de/erpnext_germany": [release("v16.3.0"), release("v16.2.2")],
		"encircle360-oss/briefbote": [release("v0.1.0")],
	}
	monkeypatch.setattr(urllib.request, "urlopen", FakeReleases(releases))
	return repo


def test_validate_notes_a_fork_and_a_branch(fork_and_branch, capsys):
	assert main(["validate"]) == 0
	assert capsys.readouterr().out == (
		"apps.json is valid: 5 apps on Frappe v16.60.2\n"
		f"note: {FORK_NOTE}\n"
		"note: briefbote: the branch main, not a release\n"
	)


def test_release_check_refuses_a_branch(fork_and_branch, capsys):
	assert main(["release-check", "--ref", "refs/tags/v16.60.0-1"]) == 1
	assert capsys.readouterr().err == (
		"refs/tags/v16.60.0-1 cannot be released:\n"
		"- briefbote is pinned to the branch main, not to a release; "
		"python -m erp_germany_tools bump --write moves it to its newest release\n"
	)


def test_release_check_notes_a_fork(fork_and_branch, capsys):
	(fork_and_branch / "apps.json").write_text(
		FORK_AND_BRANCH.replace('"branch": "main"', '"branch": "v0.1.0"'), encoding="utf-8"
	)
	assert main(["release-check", "--ref", "refs/tags/v16.60.0-1"]) == 0
	assert capsys.readouterr().out == (
		f"v16.60.0-1 is a release of ERPNext v16.60.0 as apps.json pins it\nnote: {FORK_NOTE}\n"
	)


def test_check_versions_compares_a_fork_with_upstream_and_a_branch_with_every_release(
	fork_and_branch, capsys
):
	assert main(["check-versions"]) == 0
	out = capsys.readouterr().out
	assert (
		"| erpnext_germany | v16.2.2-encircle360.4 | v16.3.0 | "
		"fork of alyf-de/erpnext_germany v16.2.2, upstream has a newer release |\n"
		"| briefbote | main | v0.1.0 | branch, a release is available |\n"
	) in out


def test_bump_moves_a_branch_to_its_release_and_keeps_a_fork(fork_and_branch, capsys):
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out == (
		"erpnext_germany: v16.2.2-encircle360.4 stays, bump never moves a fork; "
		"check-versions compares it with alyf-de/erpnext_germany\n"
		"briefbote: main -> v0.1.0\n"
		"wrote apps.json\n"
	)
	assert (fork_and_branch / "apps.json").read_text(encoding="utf-8") == FORK_AND_BRANCH.replace(
		'"branch": "main"', '"branch": "v0.1.0"'
	)
	assert main(["bump", "--write"]) == 0
	assert capsys.readouterr().out == (
		"erpnext_germany: v16.2.2-encircle360.4 stays, bump never moves a fork; "
		"check-versions compares it with alyf-de/erpnext_germany\n"
		"every pin is on the newest release of its major version\n"
	)
