import runpy
import sys

import pytest

from erp_germany_tools.constraints import constraints, main

FRAPPE_PYPROJECT = """\
[project]
name = "frappe"
dependencies = [
    "python-dateutil~=2.9.0.post0",
    "fonttools[woff]>=4.68.0",
    "plutoprint~=0.23.0; sys_platform == 'linux'",
    "gunicorn @ git+https://github.com/frappe/gunicorn@54b59ca884c79dcf04d4882658a32bbaf17e999f",
]

[project.optional-dependencies]
dev = ["pytest"]
"""


def test_constraints_are_the_dependencies_of_the_project_as_written():
	# uv takes extras, markers and direct references in a constraints file, so every requirement stays as Frappe
	# states it.
	assert constraints(FRAPPE_PYPROJECT) == [
		"python-dateutil~=2.9.0.post0",
		"fonttools[woff]>=4.68.0",
		"plutoprint~=0.23.0; sys_platform == 'linux'",
		"gunicorn @ git+https://github.com/frappe/gunicorn@54b59ca884c79dcf04d4882658a32bbaf17e999f",
	]


def test_optional_dependencies_constrain_nothing():
	assert "pytest" not in constraints(FRAPPE_PYPROJECT)


@pytest.mark.parametrize(
	"pyproject",
	[
		"[tool.ruff]\nline-length = 110\n",
		'[project]\nname = "frappe"\ndynamic = ["dependencies"]\n',
		'[project]\nname = "frappe"\ndependencies = []\n',
		'[project]\nname = "frappe"\ndependencies = "python-dateutil"\n',
		'[project]\nname = "frappe"\ndependencies = ["python-dateutil", 2]\n',
		'[project]\nname = "frappe"\ndependencies = ["python-dateutil", " "]\n',
	],
)
def test_a_project_without_a_list_of_dependencies_is_an_error(pyproject):
	# An empty constraints file would let the apps move Frappe's packages again without anyone noticing.
	with pytest.raises(ValueError, match="no list of dependencies"):
		constraints(pyproject)


def test_a_file_that_is_no_toml_is_an_error():
	with pytest.raises(ValueError, match="cannot be read"):
		constraints("[project\n")


# main


def test_main_prints_one_constraint_per_line(tmp_path, capsys):
	pyproject = tmp_path / "pyproject.toml"
	pyproject.write_text(FRAPPE_PYPROJECT, encoding="utf-8")
	assert main([str(pyproject)]) == 0
	assert capsys.readouterr().out == "\n".join(constraints(FRAPPE_PYPROJECT)) + "\n"


def test_main_needs_exactly_the_pyproject(capsys):
	assert main([]) == 1
	assert main(["a", "b"]) == 1
	assert capsys.readouterr().err == "usage: python -m erp_germany_tools.constraints PYPROJECT\n" * 2


def test_the_module_runs_on_its_own(tmp_path, monkeypatch, capsys):
	pyproject = tmp_path / "pyproject.toml"
	pyproject.write_text('[project]\nname = "frappe"\ndependencies = ["redis~=6.4.0"]\n', encoding="utf-8")
	monkeypatch.setattr(sys, "argv", ["constraints.py", str(pyproject)])
	# The tests import erp_germany_tools.constraints already; runpy has to execute it afresh.
	monkeypatch.delitem(sys.modules, "erp_germany_tools.constraints")
	with pytest.raises(SystemExit) as exit_info:
		runpy.run_module("erp_germany_tools.constraints", run_name="__main__")
	assert exit_info.value.code == 0
	assert capsys.readouterr().out == "redis~=6.4.0\n"
