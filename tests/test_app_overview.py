"""The overview at the top of the workspace ERP-Germany, read from the files without a bench: the picture of the four
messengers, the headline, the version of the distribution, the apps of the site and the way to the workspaces of the
messengers that the site has."""

import json

from app_markup import APP, ROOT, Markup, colours, german, remote, translations
from erp_germany.overview import (
	BLOCK,
	PICTURE,
	TEXTS,
	TITLE,
	WORKSPACES,
	InstalledApp,
	Shortcut,
	render,
	shortcuts,
	workspace_route,
)
from erp_germany_tools.apps import OWN_APPS

APPS = (
	InstalledApp("Frappe Framework", "16.61.0"),
	InstalledApp("ERPNext", "16.61.0"),
	InstalledApp("Steuerbote", "0.16.0"),
	InstalledApp("ERP-Germany", "16.61.0.29"),
)
EVERY_SIBLING = (
	"frappe",
	"erpnext",
	"steuerbote",
	"briefbote",
	"bankbote",
	"forderungsbote",
	"versandbote",
	"kanzleibote",
	"automatisierungsbote",
	"erp_germany",
)
# What the overview shows in German, word for word.
GERMAN = (
	"Digitale Souveränität für deutsche Unternehmen.",
	"Diese Installation läuft mit ERP-Germany, der Distribution von ERPNext für deutsche Unternehmen.",
	"Version der Distribution: 16.61.0-29",
	"Apps auf dieser Site",
	"Frappe Framework 16.61.0",
	"ERPNext 16.61.0",
	"Steuerbote 0.16.0",
	"ERP-Germany 16.61.0.29",
	"Arbeitsbereiche der Boten",
)
UNKNOWN = "Version der Distribution: unbekannt (läuft nicht aus einem Image von ERP-Germany)"


def every_workspace(_name: str) -> bool:
	return True


def german_overview(version: str | None = "16.61.0-29", installed=EVERY_SIBLING) -> str:
	return render(german, version, APPS, shortcuts(installed, every_workspace))


def test_the_messengers_have_their_workspaces_by_the_names_their_apps_ship():
	assert [(shortcut.app, shortcut.title, shortcut.workspace) for shortcut in WORKSPACES] == [
		("steuerbote", "Steuerbote", "Steuern"),
		("briefbote", "Briefbote", "Geschäftspost"),
		("bankbote", "Bankbote", "Bankbote"),
		("forderungsbote", "Forderungsbote", "Forderungsbote"),
		("versandbote", "Versandbote", "Versandbote"),
		("kanzleibote", "Kanzleibote", "Kanzleibote"),
		("automatisierungsbote", "Automatisierungsbote", "Automatisierungsbote"),
	]


def test_a_workspace_opens_under_the_route_of_the_desk():
	assert workspace_route("Steuern") == "/desk/steuern"
	assert workspace_route("Geschäftspost") == "/desk/gesch%C3%A4ftspost"
	assert workspace_route("ERP-Germany") == "/desk/erp-germany"
	assert workspace_route("Two Words") == "/desk/two-words"


def test_shows_the_picture_the_headline_the_version_and_the_apps_in_german():
	parsed = Markup(german_overview())
	lines = parsed.lines()
	for text in GERMAN:
		assert text in lines
	(picture,) = [attributes for tag, attributes in parsed.elements if tag == "img"]
	assert picture["src"] == PICTURE == "/assets/erp_germany/images/boten-team.svg"
	assert picture["alt"] == german(TEXTS[0])
	assert picture["alt"].startswith("Bankbote, Automatisierungsbote, Steuerbote und Briefbote")


def test_says_clearly_when_it_runs_from_no_image_of_erp_germany():
	assert UNKNOWN in Markup(german_overview(None)).lines()


def test_leads_to_the_workspace_of_each_messenger_the_site_has():
	links = [(text, attributes["href"]) for text, attributes in Markup(german_overview()).links]
	assert links == [
		("Steuerbote", "/desk/steuern"),
		("Briefbote", "/desk/gesch%C3%A4ftspost"),
		("Bankbote", "/desk/bankbote"),
		("Forderungsbote", "/desk/forderungsbote"),
		("Versandbote", "/desk/versandbote"),
		("Kanzleibote", "/desk/kanzleibote"),
		("Automatisierungsbote", "/desk/automatisierungsbote"),
	]
	lines = Markup(german_overview()).lines()
	assert "Steuerbote Steuern" in lines
	assert "Briefbote Geschäftspost" in lines


def test_leads_nowhere_for_an_app_the_site_does_not_have():
	installed = ("frappe", "erpnext", "bankbote", "erp_germany")
	assert [shortcut.app for shortcut in shortcuts(installed, every_workspace)] == ["bankbote"]
	assert [text for text, _ in Markup(german_overview(installed=installed)).links] == ["Bankbote"]


def test_leads_nowhere_for_a_workspace_the_user_may_not_open():
	assert [shortcut.app for shortcut in shortcuts(EVERY_SIBLING, lambda name: name != "Steuern")] == [
		"briefbote",
		"bankbote",
		"forderungsbote",
		"versandbote",
		"kanzleibote",
		"automatisierungsbote",
	]


def test_shows_no_heading_for_workspaces_when_the_site_has_no_messenger():
	markup = german_overview(installed=("frappe", "erpnext", "erp_germany"))
	assert Markup(markup).links == []
	assert "Arbeitsbereiche der Boten" not in Markup(markup).lines()


def test_the_links_stay_in_the_desk():
	for _text, attributes in Markup(german_overview()).links:
		assert (attributes["href"] or "").startswith("/desk/")
		assert "target" not in attributes


def test_loads_nothing_from_another_site_and_follows_the_colours_of_the_desk():
	markup = german_overview()
	assert remote(markup) == []
	assert colours(markup) == []
	assert "var(--text-color" in markup


def test_wraps_on_a_narrow_screen():
	markup = german_overview()
	parsed = Markup(markup)
	(section,) = [attributes for tag, attributes in parsed.elements if tag == "section"]
	assert "flex-wrap: wrap" in (section["style"] or "")
	assert "max-width: 100%" in markup
	assert "min-width: 0" in markup


def test_escapes_what_it_is_given():
	markup = render(
		lambda text: f"<b>{text}</b>",
		"1<2",
		(InstalledApp("<i>App</i>", "1&2"),),
		(Shortcut("x", "<u>X</u>", "A&B"),),
	)
	assert "<b>" not in markup
	assert "<i>" not in markup
	assert "<u>" not in markup
	assert "1&lt;2" in markup
	assert 'href="/desk/a%26b"' in markup


def test_every_text_reads_in_german():
	assert sorted(set(TEXTS) - translations().keys()) == []
	assert german(TITLE) == BLOCK


def test_the_picture_is_the_one_of_the_documentation():
	assert (APP / "public" / "images" / "boten-team.svg").read_bytes() == (
		ROOT / "docs" / "bilder" / "boten-team.svg"
	).read_bytes()


def test_each_messenger_is_an_app_of_the_image():
	"""The site test checks that each of these workspaces is on a site with all apps."""
	repositories = {entry["url"].rpartition("/")[2] for entry in json.loads((ROOT / "apps.json").read_text())}
	assert {shortcut.app for shortcut in WORKSPACES} <= repositories


def test_every_own_app_of_the_image_has_its_workspace_in_the_overview():
	own = {url.rpartition("/")[2] for url in OWN_APPS}
	assert {shortcut.app for shortcut in WORKSPACES} == own
