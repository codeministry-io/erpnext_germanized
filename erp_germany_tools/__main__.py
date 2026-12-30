"""The command line of the tools: `python -m erp_germany_tools <command>`, run from the repository root.

Every command exits with 0 when it succeeds and with 1 and a message on stderr on any problem.
"""

import argparse
import re
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from erp_germany_tools import distribution, layers, proposals, readme, versions
from erp_germany_tools.apps import (
	APPS_JSON,
	GITHUB,
	OWN_APPS,
	App,
	frappe_app,
	is_branch,
	is_fork_tag,
	load_apps,
	pin_note,
	split_apps,
	validate,
)
from erp_germany_tools.containerfile import CONTAINERFILE, frappe_tag, pins
from erp_germany_tools.node_modules import prune
from erp_germany_tools.summary import markdown
from erp_germany_tools.tags import TAG_PREFIX, image_tags, parse_release, release_check

type Command = Callable[[argparse.Namespace], int]


def _words(text: str) -> list[str]:
	# Lists come separated by commas, as build-push-action takes tags, or by lines, as git prints tags.
	return [word for word in re.split(r"[\s,]+", text) if word]


def _report(headline: str, problems: Sequence[str]) -> int:
	print(headline, file=sys.stderr)
	for problem in problems:
		print(f"- {problem}", file=sys.stderr)
	return 1


def _notes(apps: Sequence[App]) -> None:
	for app in apps:
		if note := pin_note(app):
			print(f"note: {note}")


def _valid_pins() -> tuple[tuple[App, ...], str]:
	apps, tag = load_apps(), frappe_tag()
	if problems := validate(apps, tag):
		raise ValueError("apps.json breaks the rules of the image: " + "; ".join(problems))
	return apps, tag


def _validate(args: argparse.Namespace) -> int:
	apps, tag = load_apps(), frappe_tag()
	if problems := validate(apps, tag):
		return _report("apps.json breaks the rules of the image:", problems)
	print(f"apps.json is valid: {len(apps)} apps on Frappe {tag}")
	_notes(apps)
	return 0


def _tags(args: argparse.Namespace) -> int:
	print(",".join(image_tags(args.ref, args.sha, _words(args.existing))))
	return 0


def _release_check(args: argparse.Namespace) -> int:
	if not args.ref.startswith(TAG_PREFIX):
		raise ValueError(f"{args.ref} is not a tag ref like refs/tags/v16.60.0-1")
	tag = args.ref.removeprefix(TAG_PREFIX)
	apps = load_apps()
	problems = release_check(tag, apps)
	problems += distribution.check(
		tag, distribution.app_version(), distribution.CHANGELOG.read_text(encoding="utf-8")
	)
	if problems:
		return _report(f"{args.ref} cannot be released:", problems)
	print(f"{tag} is a release of ERPNext v{parse_release(tag).erpnext} as apps.json pins it")
	_notes(apps)
	return 0


def _summary(args: argparse.Namespace) -> int:
	print(markdown(load_apps(), pins(CONTAINERFILE.read_text(encoding="utf-8")), _words(args.tags)), end="")
	return 0


def _check_versions(args: argparse.Namespace) -> int:
	apps, tag = _valid_pins()
	print(versions.table(versions.check(apps, tag)), end="")
	return 0


def _bump(args: argparse.Namespace) -> int:
	apps, tag = _valid_pins()
	new_apps, new_tag = versions.bump(apps, tag)
	before, after = (frappe_app(tag), *apps), (frappe_app(new_tag), *new_apps)
	changes = [(old, new) for old, new in zip(before, after, strict=True) if old.tag != new.tag]
	for app in apps:
		if is_fork_tag(app.tag) and app.upstream:
			print(
				f"{app.name}: {app.tag} stays, bump never moves a fork; "
				f"check-versions compares it with {app.upstream.removeprefix(GITHUB)}"
			)
	if not changes:
		print("every pin is on the newest release of its major version")
		return 0
	for old, new in changes:
		print(f"{old.name}: {old.tag} -> {new.tag}")
	if not args.write:
		print("nothing written: pass --write to change apps.json and the Containerfile")
		return 0
	written = []
	if new_apps != apps:
		versions.write_apps(APPS_JSON, new_apps)
		written.append("apps.json")
	if new_tag != tag:
		versions.write_frappe_tag(CONTAINERFILE, new_tag)
		written.append("the Containerfile")
	print("wrote " + " and ".join(written))
	return 0


def _readme(args: argparse.Namespace) -> int:
	apps, tag, app_version = load_apps(), frappe_tag(), distribution.app_version()
	text = readme.README.read_text(encoding="utf-8")
	if args.write:
		updated = readme.update(text, apps, tag, app_version)
		if updated == text:
			print("README.md: the versions of the app table are up to date")
		else:
			readme.README.write_text(updated, encoding="utf-8")
			print("README.md: updated the versions of the app table")
		return 0
	if problems := readme.check(text, apps, tag, app_version):
		return _report("README.md is not in step with the pins:", problems)
	print(
		f"README.md lists frappe and the {len(apps)} apps with their pinned versions, and erp_germany {app_version}"
	)
	return 0


def _prune_node_modules(args: argparse.Namespace) -> int:
	for line in prune(args.bench):
		print(line)
	return 0


def _split_apps(args: argparse.Namespace) -> int:
	core, own = split_apps(load_apps())
	args.out.mkdir(parents=True, exist_ok=True)
	versions.write_apps(args.out / "core.json", core)
	versions.write_apps(args.out / "own.json", own)
	print(f"core.json: {', '.join(app.name for app in core)}")
	print(f"own.json: {', '.join(app.name for app in own) or 'no app'}")
	return 0


def _bench_delta(args: argparse.Namespace) -> int:
	found = layers.delta(args.base, args.full, args.out / "bench")
	(args.out / "removed").write_text("".join(f"{path}\n" for path in found.removed), encoding="utf-8")
	print(f"{args.full} against {args.base}: {found.summary()}")
	for label, paths in (("changed", found.changed), ("removed", found.removed)):
		for path in paths:
			print(f"{label}: {path}")
	return 0


def _layer_diff(args: argparse.Namespace) -> int:
	before, after = layers.image_layers(args.before), layers.image_layers(args.after)
	new = layers.new_layers(before, after)
	size = sum(layer.size for layer in new)
	print(layers.table(before, after), end="")
	print(
		f"\n{len(new)} of {len(after)} layers of {args.after} are not in {args.before}: "
		f"{size / layers.MEGABYTE:.1f} MB to pull, the limit is {args.limit_mb} MB"
	)
	if size > args.limit_mb * layers.MEGABYTE:
		return _report(f"{args.after} changes more layers than the limit allows:", [f"{size} bytes to pull"])
	return 0


def _pin_previous(args: argparse.Namespace) -> int:
	apps = load_apps()
	matches = [app for app in apps if app.name == args.app]
	if not matches or matches[0].url not in OWN_APPS:
		raise ValueError(f"{args.app} is no app of OWN_APPS in apps.json")
	app = matches[0]
	if is_branch(app.tag):
		previous = versions.latest_release(app.owner_repo, None)
	else:
		previous = versions.previous_release(app.owner_repo, app.tag)
	if previous is None:
		raise ValueError(f"{app.owner_repo} has no release before {app.tag}")
	versions.write_apps(APPS_JSON, [App(a.url, previous) if a == app else a for a in apps])
	print(f"{app.name}: {app.tag} -> {previous}")
	return 0


def _superseded_proposals(args: argparse.Namespace) -> int:
	for number in proposals.superseded(proposals.parse_pulls(sys.stdin.read()), args.current):
		print(number)
	return 0


def _parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		prog="python -m erp_germany_tools",
		description="Tools for the ERP-Germany image recipe, run from the repository root.",
	)
	commands = parser.add_subparsers(dest="command", metavar="command", required=True)

	def command(name: str, run: Command, purpose: str) -> argparse.ArgumentParser:
		subparser = commands.add_parser(name, help=purpose, description=purpose)
		subparser.set_defaults(run=run)
		return subparser

	command("validate", _validate, "check apps.json against the rules of the image")
	tags = command("tags", _tags, "print the image tags of a git ref, separated by commas")
	tags.add_argument(
		"--ref", required=True, help="the git ref, such as refs/heads/main or refs/tags/v16.60.0-1"
	)
	tags.add_argument("--sha", required=True, help="the commit of the ref")
	tags.add_argument(
		"--existing",
		default="",
		help="the release tags of the repository as git tag -l 'v*' lists them, separated by whitespace or commas",
	)
	release = command(
		"release-check",
		_release_check,
		"check that a release tag names the pinned ERPNext, the version of erp_germany and a section of the changelog",
	)
	release.add_argument("--ref", required=True, help="the tag ref, such as refs/tags/v16.60.0-1")
	summary = command("summary", _summary, "print the apps, pins and tags of a build as Markdown")
	summary.add_argument("--tags", default="", help="the image tags, separated by commas or whitespace")
	command("check-versions", _check_versions, "compare the pins with the newest releases on GitHub")
	bump = command("bump", _bump, "move every pin to the newest release on its major version")
	bump.add_argument("--write", action="store_true", help="write apps.json and the Containerfile")
	readme_command = command("readme", _readme, "check or update the app table of README.md")
	mode = readme_command.add_mutually_exclusive_group(required=True)
	mode.add_argument("--check", action="store_true", help="fail when the table differs from the pins")
	mode.add_argument(
		"--write",
		action="store_true",
		help="set the Version cells to the pins and the version of erp_germany",
	)
	prune_command = command(
		"prune-node-modules",
		_prune_node_modules,
		"remove the Node.js packages of a bench that nothing loads after the build (runs in the image build)",
	)
	prune_command.add_argument(
		"bench", type=Path, help="the bench directory, such as /home/frappe/frappe-bench"
	)
	split = command(
		"split-apps",
		_split_apps,
		"write apps.json as core.json without and own.json with the apps of OWN_APPS (runs in the image build)",
	)
	split.add_argument("--out", type=Path, required=True, help="the directory to write both files to")
	delta = command(
		"bench-delta",
		_bench_delta,
		"copy what one bench adds to or changes in another to OUT/bench and list what it removes in OUT/removed "
		"(runs in the image build)",
	)
	delta.add_argument("base", type=Path, help="the bench without the apps of OWN_APPS")
	delta.add_argument("full", type=Path, help="the same bench with the apps of OWN_APPS")
	delta.add_argument("out", type=Path, help="a directory that does not exist yet")
	diff = command(
		"layer-diff",
		_layer_diff,
		"compare the layers of two images in OCI layout directories and fail when the second needs too much",
	)
	diff.add_argument("before", type=Path, help="the OCI layout directory of the first image")
	diff.add_argument("after", type=Path, help="the OCI layout directory of the second image")
	diff.add_argument(
		"--limit-mb",
		type=int,
		required=True,
		help="the most megabytes of compressed layers the second image may add to the first",
	)
	previous = command(
		"pin-previous",
		_pin_previous,
		"move the pin of one app of OWN_APPS in apps.json back to its previous release",
	)
	previous.add_argument("app", help="the repository name of the app, such as bankbote")
	superseded = command(
		"superseded-proposals",
		_superseded_proposals,
		"read the open pull requests as gh pr list --json number,headRefName,baseRefName,isCrossRepository "
		"prints them on stdin and print the proposals of the workflow App versions that the current one replaces",
	)
	superseded.add_argument(
		"--current", type=int, required=True, help="the number of the pull request the workflow just opened"
	)
	return parser


def main(argv: Sequence[str] | None = None) -> int:
	"""Run one command and return its exit code."""
	try:
		args = _parser().parse_args(argv)
	except SystemExit as exit_request:
		# argparse exits with 2 on usage errors; the tools exit with 1 on every problem.
		return 0 if exit_request.code == 0 else 1
	try:
		return args.run(args)
	except (OSError, ValueError) as error:
		print(f"error: {error}", file=sys.stderr)
		return 1


if __name__ == "__main__":
	sys.exit(main())
