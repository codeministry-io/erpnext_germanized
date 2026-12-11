"""Über ERP-Germany, read from the files without a bench: the block at the bottom of the workspace ERP-Germany that says
who makes ERP-Germany, which version runs and where its source, documentation, issues and community chat are."""

from app_markup import APP, ROOT, Markup, colours, german, remote, translations
from erp_germany import __version__
from erp_germany.about import BLOCK, LICENCE, LINKS, TEXTS, TITLE, render

REPOSITORY = "https://github.com/encircle360-oss/erp-germany"
# What the block shows in German, word for word, and where its links lead.
GERMAN = {
	"title": "ERP-Germany 16.61.0-29",
	"licence": "ERP-Germany ist freie Software (Apache-2.0) der encircle360 GmbH und aller Mitwirkenden.",
	"services": "Einführung, Betrieb und Unterstützung: encircle360.com",
}
GERMAN_LINKS = [
	("Quelltext", REPOSITORY),
	("Dokumentation", f"{REPOSITORY}/tree/main/docs"),
	("Fehler melden", f"{REPOSITORY}/issues"),
	("Community (Matrix)", "https://matrix.to/#/#oss:encircle360.com"),
	("Haftungsausschluss", f"{REPOSITORY}#haftungsausschluss"),
	("encircle360.com", "https://encircle360.com/?ref=erp-germany"),
]


def german_block() -> str:
	return render(german, "16.61.0-29")


def test_shows_the_logo_the_version_the_licence_and_the_links_in_german():
	parsed = Markup(german_block())
	assert ("img", "/assets/erp_germany/images/erp-germany-logo.svg") in [
		(tag, attributes.get("src")) for tag, attributes in parsed.elements
	]
	assert (APP / "public" / "images" / "erp-germany-logo.svg").is_file()
	lines = parsed.lines()
	for text in GERMAN.values():
		assert text in lines
	assert [(text, attributes["href"]) for text, attributes in parsed.links] == GERMAN_LINKS


def test_shows_the_version_it_is_given_and_by_default_that_of_the_app():
	assert f"ERP-Germany {__version__}" in Markup(render(str)).lines()
	assert "ERP-Germany 16.62.0-1" in Markup(render(str, "16.62.0-1")).lines()
	assert "ERP-Germany 1&lt;2" in render(str, "1<2")


def test_names_the_publisher_and_the_licence_of_the_repository():
	assert "encircle360 GmbH" in LICENCE
	assert "(Apache-2.0)" in LICENCE
	assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_the_pages_it_links_in_the_repository_exist():
	for _text, url in LINKS:
		path = url.removeprefix(f"{REPOSITORY}/").split("/", 2)
		if path[0] in {"blob", "tree"}:
			assert (ROOT / path[2]).exists(), url
	assert "## Haftungsausschluss" in (ROOT / "README.md").read_text(encoding="utf-8").splitlines()


def test_every_link_opens_in_a_new_tab_without_telling_where_it_came_from():
	for _text, attributes in Markup(german_block()).links:
		assert attributes.get("target") == "_blank"
		assert set((attributes.get("rel") or "").split()) == {"noopener", "noreferrer"}


def test_loads_nothing_from_another_site():
	assert remote(german_block()) == []


def test_follows_the_colours_of_the_desk_in_light_and_dark():
	markup = german_block()
	assert colours(markup) == []
	for variable in ("--border-color", "--card-bg", "--text-color"):
		assert f"var({variable}" in markup


def test_wraps_on_a_narrow_screen():
	parsed = Markup(german_block())
	(section,) = [attributes for tag, attributes in parsed.elements if tag == "section"]
	assert "flex-wrap: wrap" in (section["style"] or "")
	assert "min-width: 0" in german_block()


def test_escapes_what_a_translation_brings():
	assert "<b>" not in render(lambda text: f"<b>{text}</b>")


def test_every_text_reads_in_german():
	assert sorted(set(TEXTS) - translations().keys()) == []
	assert german(TITLE) == BLOCK
