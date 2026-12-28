"""Checks of the files of this repository, so that a change to one of them cannot leave the others behind."""

import re
from pathlib import Path

import pytest

from erp_germany_tools.apps import load_apps, validate
from erp_germany_tools.containerfile import (
	base_image,
	copied_files,
	downloads,
	entrypoint,
	frappe_tag,
	header,
	instructions,
	pins,
	split_digest,
)
from erp_germany_tools.proposals import PROPOSAL_BASE, PROPOSAL_BRANCH
from erp_germany_tools.versions import write_apps

ROOT = Path(__file__).resolve().parents[1]
APPS_JSON = ROOT / "apps.json"
CONTAINERFILE = ROOT / "Containerfile"
IMAGE_WORKFLOW = ROOT / ".github" / "workflows" / "build.yml"
VERSIONS_WORKFLOW = ROOT / ".github" / "workflows" / "versions.yml"
PRE_COMMIT_CONFIG = ROOT / ".pre-commit-config.yaml"
REQUIREMENTS_DEV = ROOT / "requirements-dev.txt"
FRAPPE_DOCKER_FILES = "https://raw.githubusercontent.com/frappe/frappe_docker/"


def hook_revisions() -> dict[str, str]:
	"""The rev of each hook repository in .pre-commit-config.yaml, where rev follows repo directly."""
	text = PRE_COMMIT_CONFIG.read_text(encoding="utf-8")
	return dict(re.findall(r"^\s*- repo: *(\S+) *\n\s*rev: *['\"]?([^'\"\s]+)['\"]? *$", text, re.MULTILINE))


def development_pins() -> dict[str, str]:
	"""The exact versions of requirements-dev.txt by package."""
	text = REQUIREMENTS_DEV.read_text(encoding="utf-8")
	return dict(re.findall(r"^([A-Za-z0-9._-]+)==(\S+)$", text, re.MULTILINE))


def test_apps_json_follows_the_rules_of_the_image():
	assert validate(load_apps(APPS_JSON), frappe_tag(CONTAINERFILE)) == []


def test_the_first_from_names_the_image_of_the_python_and_debian_pins():
	# Dependabot updates the literal FROM, the other stages and the labels read the ARGs.
	text = CONTAINERFILE.read_text(encoding="utf-8")
	pinned = pins(text)
	image, _ = split_digest(base_image(text))
	assert image == f"python:{pinned['PYTHON_VERSION']}-slim-{pinned['DEBIAN_BASE']}"


def test_the_first_from_pins_the_base_image_by_digest():
	# The tag moves with every patch release of Python and every rebuild on Debian, but without a digest in
	# the FROM, Dependabot has nothing to propose.
	_, digest = split_digest(base_image(CONTAINERFILE.read_text(encoding="utf-8")))
	assert digest is not None


@pytest.mark.parametrize(
	("hook", "tool"),
	[
		("https://github.com/astral-sh/ruff-pre-commit", "ruff"),
		("https://github.com/zizmorcore/zizmor-pre-commit", "zizmor"),
	],
)
def test_the_hooks_run_the_versions_that_requirements_dev_pins(hook, tool):
	# The CI runs ruff and zizmor from requirements-dev.txt, pre-commit from the hooks. Dependabot updates the
	# two files as separate ecosystems, so a version that moves in only one of them fails here.
	assert hook_revisions()[hook] == f"v{development_pins()[tool]}"


def test_apps_json_has_the_format_that_bump_writes(tmp_path):
	rewritten = tmp_path / "apps.json"
	write_apps(rewritten, load_apps(APPS_JSON))
	assert rewritten.read_text(encoding="utf-8") == APPS_JSON.read_text(encoding="utf-8")


def image_labels() -> dict[str, str]:
	"""The labels of the LABEL instruction of the Containerfile, by key without the prefix of the OCI annotations."""
	text = CONTAINERFILE.read_text(encoding="utf-8")
	(instruction,) = re.findall(r"^LABEL ((?:.*\\\n)*.*)$", text, re.MULTILINE)
	return {
		key.removeprefix("org.opencontainers.image."): value
		for key, value in re.findall(r'(\S+)="([^"]*)"', instruction)
	}


def test_the_labels_name_the_image_its_maker_and_where_to_read_about_it():
	repository = "https://github.com/encircle360-oss/erp-germany"
	labels = image_labels()
	assert {
		key: labels.get(key) for key in ("title", "vendor", "authors", "url", "source", "documentation")
	} == {
		"title": "ERP-Germany",
		"vendor": "encircle360 GmbH",
		"authors": "encircle360 GmbH and contributors <oss@encircle360.com>",
		"url": repository,
		"source": repository,
		"documentation": f"{repository}#readme",
	}
	assert labels["description"].startswith("ERPNext 16 for German companies")


def frappe_docker_downloads() -> dict[str, str]:
	"""The destination of each file the Containerfile fetches from frappe_docker, by its path in the release."""
	fetched = {}
	for download in downloads(CONTAINERFILE.read_text(encoding="utf-8")):
		if download.url.startswith(FRAPPE_DOCKER_FILES):
			_, path = download.url.removeprefix(FRAPPE_DOCKER_FILES).split("/", 1)
			fetched[path] = download.destination
	return fetched


def test_the_files_of_frappe_docker_come_unchanged_from_one_release():
	# The header lists every change against frappe_docker; its scripts stay as published, so that the next release
	# can be compared with them and a changed file fails the build.
	fetched = [
		download
		for download in downloads(CONTAINERFILE.read_text(encoding="utf-8"))
		if download.url.startswith(FRAPPE_DOCKER_FILES)
	]
	assert len({download.url.removeprefix(FRAPPE_DOCKER_FILES).split("/")[0] for download in fetched}) == 1
	assert all(download.checksum for download in fetched)
	assert {
		"resources/core/main-entrypoint.sh",
		"resources/core/start.sh",
	} <= frappe_docker_downloads().keys()


def test_the_entrypoint_runs_the_one_of_frappe_docker_and_then_the_one_of_this_repository():
	# frappe_docker's entrypoint links the assets and execs its arguments, which start with the script of this
	# repository, so docker compose and the Helm chart keep the ENTRYPOINT when they set only the command.
	text = CONTAINERFILE.read_text(encoding="utf-8")
	assert entrypoint(text) == [
		frappe_docker_downloads()["resources/core/main-entrypoint.sh"],
		"/usr/local/bin/erp-germany-entrypoint.sh",
	]
	assert ("image/erp-germany-entrypoint.sh", "/usr/local/bin/erp-germany-entrypoint.sh") in copied_files(
		text
	)


def test_the_header_names_every_file_the_image_takes_from_this_repository():
	text = CONTAINERFILE.read_text(encoding="utf-8")
	sources = [source for source, _ in copied_files(text)]
	assert sources
	for source in sources:
		assert (ROOT / source).is_file()
		assert source in header(text)


def workflow_paths() -> list[list[str]]:
	"""The path filters of the workflow Image, one list per event."""
	text = IMAGE_WORKFLOW.read_text(encoding="utf-8")
	return [
		re.findall(r"^\s*- (\S+)$", block, re.MULTILINE)
		for block in re.findall(r"^\s*paths:\n((?:\s*- \S+\n)+)", text, re.MULTILINE)
	]


def test_the_image_is_built_and_tested_when_a_file_it_takes_from_this_repository_changes():
	filters = workflow_paths()
	assert len(filters) == 2
	for source, _ in copied_files(CONTAINERFILE.read_text(encoding="utf-8")):
		for paths in filters:
			assert any(
				source == path or (path.endswith("/**") and source.startswith(path.removesuffix("**")))
				for path in paths
			), f"{source} is not in the paths of {IMAGE_WORKFLOW.name}"


def test_the_image_is_built_and_tested_when_a_folder_it_mounts_from_the_build_context_changes():
	text = CONTAINERFILE.read_text(encoding="utf-8")
	sources = {
		source
		for keyword, arguments in instructions(text)
		if keyword == "RUN"
		for mount in re.findall(r"--mount=(\S+)", arguments)
		if "from=" not in mount
		for source in re.findall(r"(?:^|,)source=([^,]+)", mount)
	}
	assert {"apps.json", "erp_germany_tools", "erp_germany"} <= sources
	for source in sources:
		for paths in workflow_paths():
			assert any(
				source == path or (path.endswith("/**") and f"{source}/".startswith(path.removesuffix("**")))
				for path in paths
			), f"{source} is not in the paths of {IMAGE_WORKFLOW.name}"


def test_the_image_builds_no_app_from_a_fork(monkeypatch: pytest.MonkeyPatch):
	"""FORKS lists the forks the image may build from; erpnext_germany is back on its own releases."""
	from erp_germany_tools.apps import FORKS

	monkeypatch.delitem(FORKS, "https://github.com/encircle360-oss/erpnext_germany")
	assert FORKS == {}
	apps = load_apps(APPS_JSON)
	assert [app.url for app in apps if app.upstream] == []
	assert {app.tag for app in apps if app.name == "erpnext_germany"} == {"v16.7.0"}
	assert [app.url for app in apps if app.name == "erpnext_germany"] == [
		"https://github.com/alyf-de/erpnext_germany"
	]


def stages() -> dict[str, tuple[str, list[str]]]:
	"""Each stage of the Containerfile by name: the image or stage it starts FROM and its instructions."""
	found: dict[str, tuple[str, list[str]]] = {}
	current = None
	for keyword, arguments in instructions(CONTAINERFILE.read_text(encoding="utf-8")):
		if keyword == "FROM":
			words = arguments.split()
			current = words[-1]
			found[current] = (words[0], [])
		elif current is not None:
			found[current][1].append(f"{keyword} {arguments}")
	return found


def test_the_own_apps_are_compared_with_the_core_bench_and_their_dependencies_of_the_same_build():
	# A new core (Frappe, ERPNext or another app) has to rebuild the own apps on top of it and compare them with
	# it again; this holds when own starts from builder, the stage core starts from, and bench-delta reads the
	# bench of own-deps, which is the bench of core with the dependencies of the own apps.
	found = stages()
	assert found["core"][0] == "builder"
	assert found["own-deps"][0] == "core"
	assert found["own"][0] == "builder"
	(delta,) = [line for line in found["own"][1] if "bench-delta" in line]
	assert "from=own-deps,source=/home/frappe/frappe-bench,target=/opt/base" in delta
	assert "bench-delta /opt/base /home/frappe/frappe-bench /home/frappe/own" in delta


def test_the_dependencies_of_the_own_apps_are_cached_on_their_list_alone():
	# A new release of an own app with the same dependencies must leave their layer as it is: the stage
	# own-requirements reads the lists from the pyproject.toml of each pin, and own-deps installs from that file
	# alone, so BuildKit keys its cache on the list and not on the pins or the tools.
	found = stages()
	(listing,) = [
		line for line in found["own-requirements"][1] if "erp_germany_tools.own_dependencies" in line
	]
	assert (
		"--mount=type=bind,from=app-lists,source=/opt/app-lists/own.json,target=/opt/frappe/own.json"
		in listing
	)
	assert "> /opt/own-requirements/requirements.txt" in listing
	(install,) = [line for line in found["own-deps"][1] if "uv pip install" in line]
	assert (
		"--mount=type=bind,from=own-requirements,source=/opt/own-requirements/requirements.txt,"
		"target=/opt/own-requirements.txt" in install
	)
	assert "own.json" not in install
	assert "erp_germany_tools" not in install
	# The difference to core comes in a step of its own, after the installation and with the tools.
	(delta,) = [line for line in found["own-deps"][1] if "bench-delta" in line]
	assert found["own-deps"][1].index(install) < found["own-deps"][1].index(delta)
	assert "from=core,source=/home/frappe/frappe-bench,target=/opt/core" in delta
	assert "bench-delta /opt/core /home/frappe/frappe-bench /home/frappe/own-deps" in delta


def test_the_own_apps_are_installed_on_the_dependencies_that_own_deps_installed():
	# The own apps find their requirements installed, so what own adds is their code and assets alone, and the
	# packages in the image are those of own-deps.
	own = stages()["own"][1]
	(removal,) = [
		i for i, line in enumerate(own) if "from=own-deps,source=/home/frappe/own-deps/removed" in line
	]
	copy = own.index(
		"COPY --from=own-deps --chown=frappe:0 /home/frappe/own-deps/bench/ /home/frappe/frappe-bench/"
	)
	(get_app,) = [i for i, line in enumerate(own) if "bench get-app" in line]
	assert removal < copy < get_app


def test_the_image_is_the_core_bench_and_only_the_differences_of_the_own_dependencies_and_apps():
	# Nothing of an earlier build of the own apps can stay in the image: backend copies the whole bench of core,
	# removes what own-deps removes, copies what it adds or changes, and does the same for own.
	backend = stages()["backend"][1]
	core_copy = backend.index(
		"COPY --from=core --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench"
	)
	(deps_removal,) = [
		i for i, line in enumerate(backend) if "from=own-deps,source=/home/frappe/own-deps/removed" in line
	]
	deps_copy = backend.index(
		"COPY --from=own-deps --chown=frappe:0 /home/frappe/own-deps/bench/ /home/frappe/frappe-bench/"
	)
	(removal,) = [i for i, line in enumerate(backend) if "from=own,source=/home/frappe/own/removed" in line]
	own_copy = backend.index(
		"COPY --from=own --chown=frappe:0 /home/frappe/own/bench/ /home/frappe/frappe-bench/"
	)
	assert core_copy < deps_removal < deps_copy < removal < own_copy
	assert [line for line in backend if line.startswith("COPY --from=")] == [
		backend[core_copy],
		backend[deps_copy],
		backend[own_copy],
	]


def test_every_app_is_installed_under_the_requirements_of_frappe():
	# bench installs each app with a uv pip install of its own, which sees only that app's requirements: ERPNext
	# allows holidays 0.110, which requires python-dateutil>=4 against Frappe's ~=2.9.0.post0. builder sets the
	# constraints before bench init, from Frappe at FRAPPE_BRANCH, and own inherits them by starting from builder.
	builder = stages()["builder"][1]
	(generate,) = [i for i, line in enumerate(builder) if "erp_germany_tools.constraints" in line]
	(env,) = [i for i, line in enumerate(builder) if line.startswith("ENV UV_CONSTRAINT=")]
	(init,) = [i for i, line in enumerate(builder) if "bench init" in line]
	assert generate < env < init
	assert '--branch="${FRAPPE_BRANCH}" "${FRAPPE_PATH}"' in builder[generate]
	constraints_file = builder[env].removeprefix("ENV UV_CONSTRAINT=")
	assert f"> {constraints_file}" in builder[generate]
	assert stages()["own"][0] == "builder"


def test_builder_installs_no_app_of_own_apps():
	(init,) = [line for line in stages()["builder"][1] if "bench init" in line]
	assert (
		"--mount=type=bind,from=app-lists,source=/opt/app-lists/core.json,target=/opt/frappe/apps.json"
		in init
	)


def workflow_steps(path: Path) -> dict[str, str]:
	"""The steps of a workflow with a name, each with its text up to the next step."""
	text = path.read_text(encoding="utf-8")
	return dict(re.findall(r"^      - name: (.+)\n((?:(?!      - ).*\n)*)", text, re.MULTILINE))


def test_a_new_app_proposal_closes_only_the_older_proposals_once_it_exists():
	steps = workflow_steps(VERSIONS_WORKFLOW)
	opening, closing = "Open the pull request", "Close the proposals the new one supersedes"
	assert list(steps).index(opening) < list(steps).index(closing)
	open_step, close_step = steps[opening], steps[closing]
	(branch,) = re.findall(r'branch="(\S+)-\$\(date -u \+%Y%m%d\)"', open_step)
	assert PROPOSAL_BRANCH.fullmatch(f"{branch}-20261214")
	assert f"gh pr create --base {PROPOSAL_BASE} " in open_step
	assert "id: open" in open_step
	assert 'echo "number=$number" >> "$GITHUB_OUTPUT"' in open_step
	assert "if: steps.open.outputs.number != ''" in close_step
	assert "NEW_PR: ${{ steps.open.outputs.number }}" in close_step
	assert f"gh pr list --base {PROPOSAL_BASE} --state open" in close_step
	assert "--json number,headRefName,baseRefName,isCrossRepository" in close_step
	assert 'superseded-proposals --current "$NEW_PR"' in close_step
	(close,) = re.findall(r"^\s*if gh pr close .*$", close_step, re.MULTILINE)
	assert '"$number" --delete-branch' in close
	assert "Überholt durch #$NEW_PR, den aktuellen Vorschlag." in close
