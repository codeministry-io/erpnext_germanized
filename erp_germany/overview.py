"""Übersicht ERP-Germany: the block at the top of the workspace ERP-Germany that says the site runs the distribution
ERP-Germany, with the picture of the four messengers, the version of the image, the apps of the site and the way to the
workspaces of the messengers the site has (overview_block.py serves it to the desk). It loads only the picture, from the
assets of the app, and its links stay in the desk."""

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from html import escape
from urllib.parse import quote

# The Custom HTML Block of the workspace, erp_germany/fixtures/custom_html_block.json, named like Über ERP-Germany.
BLOCK = "Übersicht ERP-Germany"
PICTURE = "/assets/erp_germany/images/boten-team.svg"
PICTURE_TEXT = (
	"Bankbote, Automatisierungsbote, Steuerbote and Briefbote hand their work on from hand to hand: bank statement, "
	"rule, tax return and letters, on the layered stack of ERP-Germany"
)
TITLE = "ERP-Germany overview"
HEADLINE = "Digital sovereignty for German companies."
INTRODUCTION = "This installation runs ERP-Germany, the distribution of ERPNext for German companies."
VERSION_TEXT = "Version of the distribution: {0}"
UNKNOWN = "unknown (not running from an ERP-Germany image)"
APPS = "Apps on this site"
MESSENGERS = "Workspaces of the messengers"
TEXTS = (PICTURE_TEXT, TITLE, HEADLINE, INTRODUCTION, VERSION_TEXT, UNKNOWN, APPS, MESSENGERS)


@dataclass(frozen=True)
class InstalledApp:
	"""An app of the site as the overview lists it: its title from its hooks and its version."""

	title: str
	version: str


@dataclass(frozen=True)
class Shortcut:
	"""The workspace of a messenger: the app that ships it, the title of the app and the name of the workspace."""

	app: str
	title: str
	workspace: str

	@property
	def route(self) -> str:
		return workspace_route(self.workspace)


# The workspace each messenger ships, in the order of the README; the site test checks each on a site with all apps.
WORKSPACES = (
	Shortcut("steuerbote", "Steuerbote", "Steuern"),
	Shortcut("briefbote", "Briefbote", "Geschäftspost"),
	Shortcut("bankbote", "Bankbote", "Bankbote"),
	Shortcut("forderungsbote", "Forderungsbote", "Forderungsbote"),
	Shortcut("versandbote", "Versandbote", "Versandbote"),
	Shortcut("kanzleibote", "Kanzleibote", "Kanzleibote"),
	Shortcut("automatisierungsbote", "Automatisierungsbote", "Automatisierungsbote"),
)


def workspace_route(name: str) -> str:
	"""The address of a workspace in the desk: the slug of its name (frappe.router.slug) under /desk/."""
	return "/desk/" + quote(name.lower().replace(" ", "-"), safe="")


def shortcuts(installed: Collection[str], permitted: Callable[[str], bool]) -> tuple[Shortcut, ...]:
	"""The workspaces of the messengers whose app the site has and which the user may open."""
	return tuple(
		shortcut for shortcut in WORKSPACES if shortcut.app in installed and permitted(shortcut.workspace)
	)


def _messengers(translate: Callable[[str], str], found: Sequence[Shortcut]) -> str:
	if not found:
		return ""
	items = "".join(
		f'<li class="list-inline-item"><a href="{escape(shortcut.route)}">{escape(shortcut.title)}</a>'
		+ (
			f' <span class="text-muted">{escape(shortcut.workspace)}</span>'
			if shortcut.workspace != shortcut.title
			else ""
		)
		+ "</li>"
		for shortcut in found
	)
	return (
		f'<div style="font-weight: 600; margin-top: 0.75rem;">{escape(translate(MESSENGERS))}</div>'
		f'<ul class="list-inline" style="margin: 0.25rem 0 0;">{items}</ul>'
	)


def render(
	translate: Callable[[str], str],
	version: str | None,
	apps: Sequence[InstalledApp],
	found: Sequence[Shortcut],
) -> str:
	"""The block in the language of translate, with the colours of the desk and wrapping on a narrow screen."""
	shown = escape(version) if version else escape(translate(UNKNOWN))
	listed = "".join(
		f'<li>{escape(app.title)} <span class="text-muted">{escape(app.version)}</span></li>' for app in apps
	)
	return (
		f'<section class="erp-germany-overview" aria-label="{escape(translate(TITLE))}" style="display: flex; '
		'flex-wrap: wrap; align-items: center; gap: var(--padding-lg, 1.5rem); color: var(--text-color);">'
		f'<img src="{PICTURE}" alt="{escape(translate(PICTURE_TEXT))}" width="640" height="330" '
		'style="flex: 1 1 24rem; max-width: 100%; height: auto;">'
		'<div style="flex: 1 1 18rem; min-width: 0;">'
		'<h2 style="font-size: var(--text-2xl, 1.5rem); font-weight: 600; margin: 0 0 0.5rem;">'
		f"{escape(translate(HEADLINE))}</h2>"
		f'<p style="margin: 0 0 0.75rem;">{escape(translate(INTRODUCTION))}</p>'
		f'<p style="margin: 0 0 0.75rem;">{escape(translate(VERSION_TEXT)).replace("{0}", f"<strong>{shown}</strong>")}</p>'
		f'<div style="font-weight: 600;">{escape(translate(APPS))}</div>'
		f'<ul style="margin: 0.25rem 0 0; padding-left: 1.25rem;">{listed}</ul>'
		f"{_messengers(translate, found)}"
		"</div></section>"
	)
