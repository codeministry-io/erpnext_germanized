"""Reading the HTML that the blocks of the app erp_germany render, for the tests of the app without a bench."""

import csv
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "erp_germany" / "erp_germany"
TRANSLATIONS = APP / "translations" / "de.csv"
# Frappe serves the public folder of the app under this path.
ASSETS = "/assets/erp_germany/"


def translations() -> dict[str, str]:
	with TRANSLATIONS.open(encoding="utf-8", newline="") as file:
		return dict(csv.reader(file))


def german(text: str) -> str:
	return translations().get(text, text)


class Markup(HTMLParser):
	"""The elements of a piece of HTML with their attributes, the links with their text, and the text."""

	def __init__(self, markup: str):
		super().__init__()
		self.elements: list[tuple[str, dict[str, str | None]]] = []
		self.links: list[tuple[str, dict[str, str | None]]] = []
		self.text: list[str] = []
		self._link: dict[str, str | None] | None = None
		self._link_text: list[str] = []
		self.feed(markup)

	def handle_starttag(self, tag, attrs):
		self.elements.append((tag, dict(attrs)))
		if tag == "a":
			self._link, self._link_text = dict(attrs), []

	def handle_endtag(self, tag):
		if tag == "a" and self._link is not None:
			self.links.append((" ".join("".join(self._link_text).split()), self._link))
			self._link = None

	def handle_data(self, data):
		self.text.append(data)
		if self._link is not None:
			self._link_text.append(data)

	def lines(self) -> str:
		return " ".join(line for line in (re.sub(r"\s+", " ", part).strip() for part in self.text) if line)


def remote(markup: str) -> list[str]:
	"""Whatever in a piece of HTML would make the browser load something by itself rather than on a click."""
	found = re.findall(r"<\s*(?:script|link|iframe|object|embed|video|audio|source)\b", markup, re.IGNORECASE)
	found += re.findall(r"url\(|@import|srcset", markup, re.IGNORECASE)
	parsed = Markup(markup)
	found += [
		value or ""
		for _tag, attributes in parsed.elements
		for name, value in attributes.items()
		if name in {"src", "poster", "data"} and not (value or "").startswith(ASSETS)
	]
	found += [
		attributes.get("href") or ""
		for tag, attributes in parsed.elements
		if tag != "a" and "href" in attributes
	]
	return found


def colours(markup: str) -> list[str]:
	"""Colours written into a piece of HTML instead of taken from the desk, which would break its dark mode."""
	return re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|\b(?:white|black)\b", markup)
