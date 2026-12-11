"""The pins of the Containerfile: the defaults of its ARG instructions and the image of its first FROM; and the
files it takes into the image, its ENTRYPOINT and its header."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

CONTAINERFILE = Path("Containerfile")
# The build arguments whose defaults decide what goes into the image.
PIN_ARGS = (
	"FRAPPE_BRANCH",
	"FRAPPE_PATH",
	"PYTHON_VERSION",
	"DEBIAN_BASE",
	"NODE_VERSION",
	"WKHTMLTOPDF_VERSION",
	"WKHTMLTOPDF_DISTRO",
	"INSTALL_CHROMIUM",
)
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def _default(text: str, name: str) -> re.Match[str]:
	# Instructions are case-insensitive, build argument names are not.
	pattern = re.compile(
		rf"^[ \t]*(?i:ARG)[ \t]+{re.escape(name)}=(?P<quote>[\"']?)(?P<value>[^\s\"']*)(?P=quote)[ \t]*$",
		re.MULTILINE,
	)
	matches = list(pattern.finditer(text))
	if not matches:
		raise ValueError(f"the Containerfile has no default for ARG {name}")
	if len(matches) > 1:
		raise ValueError(f"the Containerfile sets a default for ARG {name} more than once")
	return matches[0]


def arg_default(text: str, name: str) -> str:
	"""The default of `ARG <name>=<value>`, which the Containerfile must set exactly once."""
	return _default(text, name)["value"]


def set_arg_default(text: str, name: str, value: str) -> str:
	"""The Containerfile text with the default of one ARG replaced and everything else unchanged."""
	match = _default(text, name)
	return text[: match.start("value")] + value + text[match.end("value") :]


def frappe_tag(path: Path = CONTAINERFILE) -> str:
	"""The Frappe release the image is built from: the default of ARG FRAPPE_BRANCH."""
	return arg_default(path.read_text(encoding="utf-8"), "FRAPPE_BRANCH")


def base_image(text: str) -> str:
	"""The image of the first FROM, without its flags and stage name."""
	for line in text.splitlines():
		words = line.split()
		if words and words[0].upper() == "FROM":
			images = [word for word in words[1:] if not word.startswith("--")]
			if not images:
				raise ValueError("the first FROM names no image")
			return images[0]
	raise ValueError("the Containerfile has no FROM")


def split_digest(reference: str) -> tuple[str, str | None]:
	"""An image reference split into the image with its tag and the digest after the @, None without one."""
	image, at, digest = reference.partition("@")
	if not at:
		return image, None
	if _DIGEST.fullmatch(digest) is None:
		raise ValueError(f"{reference}: {digest!r} is not a sha256 digest with 64 hex digits")
	return image, digest


def pins(text: str) -> dict[str, str]:
	"""The defaults of the build arguments in PIN_ARGS, in that order."""
	return {name: arg_default(text, name) for name in PIN_ARGS}


@dataclass(frozen=True)
class Download:
	"""A file that an ADD instruction fetches from a URL."""

	url: str
	destination: str
	checksum: str | None


def instructions(text: str) -> list[tuple[str, str]]:
	"""Each instruction as its keyword in upper case and its arguments, continued lines joined, comments left out."""
	found = []
	current = ""
	for line in text.splitlines():
		stripped = line.strip()
		if not stripped or stripped.startswith("#"):
			continue
		if stripped.endswith("\\"):
			current += stripped.removesuffix("\\").strip() + " "
			continue
		current += stripped
		found.append(current)
		current = ""
	if current.strip():
		found.append(current.strip())
	return [
		(keyword.upper(), arguments.strip()) for keyword, _, arguments in (i.partition(" ") for i in found)
	]


def entrypoint(text: str) -> list[str]:
	"""The command of the last ENTRYPOINT, which has to be in exec form."""
	found = [arguments for keyword, arguments in instructions(text) if keyword == "ENTRYPOINT"]
	if not found:
		raise ValueError("the Containerfile has no ENTRYPOINT")
	try:
		command = json.loads(found[-1])
	except json.JSONDecodeError:
		command = None
	if not isinstance(command, list) or not all(isinstance(word, str) for word in command):
		raise ValueError("the ENTRYPOINT of the Containerfile is not in exec form")
	return command


def _paths(keyword: str, text: str) -> list[tuple[list[str], list[str]]]:
	"""The flags and the paths of each instruction with the keyword."""
	found = []
	for name, arguments in instructions(text):
		if name == keyword:
			words = arguments.split()
			found.append(
				([w for w in words if w.startswith("--")], [w for w in words if not w.startswith("--")])
			)
	return found


def copied_files(text: str) -> list[tuple[str, str]]:
	"""The source in the build context and the destination of each file that a COPY without --from takes."""
	return [
		(source, paths[-1])
		for flags, paths in _paths("COPY", text)
		if not any(flag.startswith("--from=") for flag in flags)
		for source in paths[:-1]
	]


def downloads(text: str) -> list[Download]:
	"""The files that ADD fetches from a URL, with destination and the checksum of --checksum, None without one."""
	found = []
	for flags, paths in _paths("ADD", text):
		checksums = [flag.removeprefix("--checksum=") for flag in flags if flag.startswith("--checksum=")]
		found.extend(
			Download(source, paths[-1], checksums[0] if checksums else None)
			for source in paths[:-1]
			if "://" in source
		)
	return found


def header(text: str) -> str:
	"""The comment lines before the first instruction, without their #."""
	lines = []
	for line in text.splitlines():
		stripped = line.strip()
		if stripped and not stripped.startswith("#"):
			break
		if stripped:
			lines.append(stripped.removeprefix("#").strip())
	return "\n".join(lines)
