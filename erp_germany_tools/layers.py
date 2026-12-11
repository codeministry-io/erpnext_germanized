"""The layers of the image: what the apps of OWN_APPS add to the bench, and which layers two builds do not share.

The image builds the bench in two steps. The stage core holds Frappe and every app but those of OWN_APPS, the stage
own adds those apps to the same bench. The image takes the bench of core in one layer and only what own adds or
changes in further small layers, so a release that changes only an app of OWN_APPS changes only small layers.
`delta` finds that difference and copies it into a directory of its own, which a COPY takes into the image.
`new_layers` compares two builds exported in the OCI layout and names the layers a pull of the second has to
download when it already has the first.
"""

import filecmp
import json
import os
import shutil
import stat
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

MEGABYTE = 1_000_000
_IMAGE_INDEX = "application/vnd.oci.image.index.v1+json"
_DOCKER_LIST = "application/vnd.docker.distribution.manifest.list.v2+json"


@dataclass
class Delta:
	"""What one tree adds to another, changes in it and removes from it, as paths relative to the trees."""

	added: list[str] = field(default_factory=list)
	changed: list[str] = field(default_factory=list)
	removed: list[str] = field(default_factory=list)
	size: int = 0

	def summary(self) -> str:
		"""One line for the build log."""
		return (
			f"{len(self.added)} added, {len(self.changed)} changed, {len(self.removed)} removed, "
			f"{self.size / MEGABYTE:.1f} MB of files"
		)


def _entries(top: Path) -> Iterator[str]:
	"""Every path below top, relative to it, parents before their children; links are not followed."""
	for directory, directories, files in os.walk(top):
		directories.sort()
		relative = Path(directory).relative_to(top)
		for name in sorted(directories + files):
			yield (relative / name).as_posix()


def _exists(path: Path) -> bool:
	"""Whether there is an entry at path, a dangling link included."""
	return path.is_symlink() or path.exists()


def _is_directory(path: Path) -> bool:
	"""Whether path is a directory itself, not a link to one."""
	return path.is_dir() and not path.is_symlink()


def _same(base: Path, full: Path) -> bool:
	"""Whether two entries of the same path are alike in type, mode, link target and content."""
	before, after = base.lstat(), full.lstat()
	# The mode holds the type of the entry as well.
	if before.st_mode != after.st_mode:
		return False
	if stat.S_ISLNK(after.st_mode):
		return base.readlink() == full.readlink()
	# A bench holds no entries but directories, links and regular files.
	if before.st_size != after.st_size:
		return False
	return before.st_mtime_ns == after.st_mtime_ns or filecmp.cmp(base, full, shallow=False)


def _copy(source: Path, target: Path) -> None:
	"""Copy one entry with its mode and times; a directory without its contents, a link as a link."""
	target.parent.mkdir(parents=True, exist_ok=True)
	if source.is_symlink():
		target.symlink_to(source.readlink())
	elif source.is_dir():
		target.mkdir(exist_ok=True)
		shutil.copystat(source, target)
	else:
		shutil.copy2(source, target)


def delta(base: Path, full: Path, out: Path) -> Delta:
	"""Copy what full adds to base or changes in it to out, at the same relative paths, and list what it removes.

	A path counts as changed when its type, its mode, the target of a link or the content of a file differs;
	another time of modification alone is no change. Each directory on the way to a copied entry is created in
	out with the mode of its counterpart in full, so that copying out over base leaves every directory as in full.
	Removed is what base has and full has not, and every path that is a directory in one tree and none in the
	other, since copying cannot turn one into the other; a removed directory is listed once, without its
	contents. out must not exist yet.
	"""
	for tree in (base, full):
		if not _is_directory(tree):
			raise ValueError(f"{tree} is not a directory")
	out.mkdir(parents=True)
	found = Delta()
	for path in _entries(full):
		source, counterpart = full / path, base / path
		if not _exists(counterpart):
			found.added.append(path)
		elif _is_directory(counterpart) and _is_directory(source):
			# A directory that stays a directory only matters for its mode; its entries are compared one by one.
			if counterpart.lstat().st_mode == source.lstat().st_mode:
				continue
			found.changed.append(path)
		elif _same(counterpart, source):
			continue
		else:
			found.changed.append(path)
		for parent in reversed(Path(path).parents[:-1]):
			if not (out / parent).exists():
				_copy(full / parent, out / parent)
		_copy(source, out / path)
		if source.is_file() and not source.is_symlink():
			found.size += source.stat().st_size
	removed_below: set[str] = set()
	for path in _entries(base):
		if Path(path).parent.as_posix() in removed_below:
			removed_below.add(path)
		elif not _exists(full / path) or _is_directory(base / path) != _is_directory(full / path):
			found.removed.append(path)
			removed_below.add(path)
	return found


@dataclass(frozen=True)
class Layer:
	"""A layer of an image manifest: the digest of its compressed blob and its size in bytes."""

	digest: str
	size: int


def _read_json(path: Path) -> dict:
	try:
		document = json.loads(path.read_text(encoding="utf-8"))
	except json.JSONDecodeError as error:
		raise ValueError(f"{path} is not valid JSON: {error}") from error
	if not isinstance(document, dict):
		raise ValueError(f"{path} holds no JSON object")
	return document


def _blob(layout: Path, digest: str) -> Path:
	algorithm, _, hexdigest = digest.partition(":")
	return layout / "blobs" / algorithm / hexdigest


def _image_manifests(layout: Path, index: dict) -> Iterator[dict]:
	for descriptor in index.get("manifests", []):
		if descriptor.get("mediaType") in (_IMAGE_INDEX, _DOCKER_LIST):
			yield from _image_manifests(layout, _read_json(_blob(layout, descriptor["digest"])))
		elif descriptor.get("platform", {}).get("os") != "unknown":
			# Attestations come as manifests of the platform unknown/unknown.
			yield _read_json(_blob(layout, descriptor["digest"]))


def image_layers(layout: Path) -> list[Layer]:
	"""The layers of the one image in an OCI layout directory, as `docker buildx build --output type=oci,tar=false`
	writes it."""
	manifests = list(_image_manifests(layout, _read_json(layout / "index.json")))
	if len(manifests) != 1:
		raise ValueError(f"{layout} holds {len(manifests)} images, not one")
	return [Layer(layer["digest"], layer["size"]) for layer in manifests[0]["layers"]]


def new_layers(before: Sequence[Layer], after: Sequence[Layer]) -> list[Layer]:
	"""The layers of after that before does not have: what a pull of after downloads next to before."""
	known = {layer.digest for layer in before}
	return [layer for layer in after if layer.digest not in known]


def table(before: Sequence[Layer], after: Sequence[Layer]) -> str:
	"""The layers of after as a Markdown table: digest, compressed size and whether before has the layer."""
	known = {layer.digest for layer in before}
	lines = ["| Layer | Digest | Compressed | In the first build |", "| ---: | --- | ---: | --- |"]
	lines += [
		f"| {number} | `{layer.digest.removeprefix('sha256:')[:12]}` | {layer.size / MEGABYTE:.1f} MB | "
		f"{'yes' if layer.digest in known else 'no'} |"
		for number, layer in enumerate(after, start=1)
	]
	return "\n".join(lines) + "\n"
