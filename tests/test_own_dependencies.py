import runpy
import sys

import pytest

from erp_germany_tools.own_dependencies import dependencies, main, requirements

AUTOMATISIERUNGSBOTE = """\
[project]
name = "automatisierungsbote"
dependencies = ["litellm==1.103.2", "pypdfium2==5.15.2"]

[project.optional-dependencies]
dev = ["pytest"]
"""
STEUERBOTE = '[project]\nname = "steuerbote"\ndependencies = [\n    "lxml>=6.0,<7",\n]\n'
BANKBOTE = '[project]\nname = "bankbote"\ndependencies = []\n'


def test_the_dependencies_of_an_app_are_those_of_its_project_as_written():
	assert dependencies(AUTOMATISIERUNGSBOTE) == ["litellm==1.103.2", "pypdfium2==5.15.2"]


def test_an_app_may_have_no_dependencies():
	# Bankbote and Briefbote need nothing beyond Frappe and ERPNext; their empty list adds nothing to the layer.
	assert dependencies(BANKBOTE) == []


@pytest.mark.parametrize(
	"pyproject",
	[
		"[tool.ruff]\nline-length = 110\n",
		'[project]\nname = "app"\ndynamic = ["dependencies"]\n',
		'[project]\nname = "app"\ndependencies = "lxml"\n',
		'[project]\nname = "app"\ndependencies = ["lxml", 2]\n',
		'[project]\nname = "app"\ndependencies = ["lxml", " "]\n',
	],
)
def test_a_project_without_a_list_of_dependencies_is_an_error(pyproject):
	# bench would install such an app's requirements from somewhere else, and they would land in the layer of the
	# apps' code again without anyone noticing.
	with pytest.raises(ValueError, match="no list of dependencies"):
		dependencies(pyproject)


def test_a_file_that_is_no_toml_is_an_error():
	with pytest.raises(ValueError, match="cannot be read"):
		dependencies("[project\n")


def test_the_requirements_of_the_apps_are_sorted_and_named_once():
	# The layer is cached on this list, so it has to read the same whatever the order of the apps and their pins.
	assert requirements([STEUERBOTE, BANKBOTE, AUTOMATISIERUNGSBOTE, STEUERBOTE]) == [
		"litellm==1.103.2",
		"lxml>=6.0,<7",
		"pypdfium2==5.15.2",
	]


def test_apps_without_dependencies_require_nothing():
	assert requirements([BANKBOTE]) == []
	assert requirements([]) == []


# main


def test_main_prints_one_requirement_per_line(tmp_path, capsys):
	paths = []
	for name, text in (("steuerbote", STEUERBOTE), ("automatisierungsbote", AUTOMATISIERUNGSBOTE)):
		path = tmp_path / f"{name}.toml"
		path.write_text(text, encoding="utf-8")
		paths.append(str(path))
	assert main(paths) == 0
	assert capsys.readouterr().out == "litellm==1.103.2\nlxml>=6.0,<7\npypdfium2==5.15.2\n"


def test_main_prints_nothing_when_no_app_requires_anything(tmp_path, capsys):
	# An empty file tells the build that there is nothing to install.
	path = tmp_path / "bankbote.toml"
	path.write_text(BANKBOTE, encoding="utf-8")
	assert main([str(path)]) == 0
	assert capsys.readouterr().out == ""


def test_main_needs_at_least_one_pyproject(capsys):
	assert main([]) == 1
	assert capsys.readouterr().err == "usage: python -m erp_germany_tools.own_dependencies PYPROJECT...\n"


def test_the_module_runs_on_its_own(tmp_path, monkeypatch, capsys):
	pyproject = tmp_path / "pyproject.toml"
	pyproject.write_text(STEUERBOTE, encoding="utf-8")
	monkeypatch.setattr(sys, "argv", ["own_dependencies.py", str(pyproject)])
	monkeypatch.delitem(sys.modules, "erp_germany_tools.own_dependencies")
	with pytest.raises(SystemExit) as exit_info:
		runpy.run_module("erp_germany_tools.own_dependencies", run_name="__main__")
	assert exit_info.value.code == 0
	assert capsys.readouterr().out == "lxml>=6.0,<7\n"
