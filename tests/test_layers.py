import json
import os
from pathlib import Path

import pytest

from erp_germany_tools.layers import Delta, Layer, delta, image_layers, new_layers, table

MANIFEST = "application/vnd.oci.image.manifest.v1+json"
INDEX = "application/vnd.oci.image.index.v1+json"


def write(path: Path, text: str, mode: int = 0o644) -> Path:
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(text, encoding="utf-8")
	path.chmod(mode)
	return path


@pytest.fixture
def trees(tmp_path: Path) -> tuple[Path, Path, Path]:
	"""A bench without and one with an app, alike in everything else; and where the difference goes."""
	base, full = tmp_path / "base", tmp_path / "full"
	for tree in (base, full):
		write(tree / "apps" / "frappe" / "hooks.py", "app_name = 'frappe'\n")
		write(tree / "sites" / "apps.txt", "frappe\n")
		(tree / "assets").mkdir()
		(tree / "assets" / "frappe").symlink_to("/bench/apps/frappe/frappe/public")
	return base, full, tmp_path / "out"


def files(top: Path) -> list[str]:
	return sorted(path.relative_to(top).as_posix() for path in top.rglob("*"))


# delta


def test_alike_trees_have_no_delta(trees):
	base, full, out = trees
	assert delta(base, full, out) == Delta()
	assert files(out) == []


def test_another_time_of_modification_alone_is_no_change(trees):
	base, full, out = trees
	os.utime(full / "sites" / "apps.txt", (0, 0))
	assert delta(base, full, out) == Delta()


def test_what_full_adds_is_copied_with_the_directories_on_its_way(trees):
	base, full, out = trees
	write(full / "apps" / "bankbote" / "bankbote" / "hooks.py", "app_name = 'bankbote'\n", 0o664)
	(full / "apps" / "bankbote").chmod(0o775)
	(full / "assets" / "bankbote").symlink_to("/bench/apps/bankbote/bankbote/public")
	found = delta(base, full, out)
	assert found.added == [
		"apps/bankbote",
		"apps/bankbote/bankbote",
		"apps/bankbote/bankbote/hooks.py",
		"assets/bankbote",
	]
	assert found.changed == found.removed == []
	assert found.size == len("app_name = 'bankbote'\n")
	assert files(out) == [
		"apps",
		"apps/bankbote",
		"apps/bankbote/bankbote",
		"apps/bankbote/bankbote/hooks.py",
		"assets",
		"assets/bankbote",
	]
	assert (out / "apps" / "bankbote").stat().st_mode & 0o777 == 0o775
	assert (out / "apps" / "bankbote" / "bankbote" / "hooks.py").stat().st_mode & 0o777 == 0o664
	assert (out / "assets" / "bankbote").readlink() == Path("/bench/apps/bankbote/bankbote/public")


def test_the_directories_on_the_way_keep_the_mode_they_have_in_full(trees):
	base, full, out = trees
	(full / "apps").chmod(0o775)
	(base / "apps").chmod(0o775)
	write(full / "apps" / "bankbote.txt", "x")
	delta(base, full, out)
	assert (out / "apps").stat().st_mode & 0o777 == 0o775


def test_a_file_with_other_content_is_changed(trees):
	base, full, out = trees
	write(full / "sites" / "apps.txt", "frappe\nbankbote\n")
	found = delta(base, full, out)
	assert found.changed == ["sites/apps.txt"]
	assert found.size == len("frappe\nbankbote\n")
	assert (out / "sites" / "apps.txt").read_text(encoding="utf-8") == "frappe\nbankbote\n"


def test_a_file_of_the_same_size_and_other_content_is_changed(trees):
	base, full, out = trees
	write(full / "sites" / "apps.txt", "erpnxt\n")
	os.utime(full / "sites" / "apps.txt", (1, 1))
	assert delta(base, full, out).changed == ["sites/apps.txt"]


def test_a_file_with_another_mode_is_changed(trees):
	base, full, out = trees
	(full / "sites" / "apps.txt").chmod(0o664)
	assert delta(base, full, out).changed == ["sites/apps.txt"]
	assert (out / "sites" / "apps.txt").stat().st_mode & 0o777 == 0o664


def test_a_directory_with_another_mode_is_changed_without_its_entries(trees):
	base, full, out = trees
	(full / "sites").chmod(0o775)
	assert delta(base, full, out).changed == ["sites"]
	assert files(out) == ["sites"]
	assert (out / "sites").stat().st_mode & 0o777 == 0o775


def test_a_link_to_another_target_is_changed(trees):
	base, full, out = trees
	(full / "assets" / "frappe").unlink()
	(full / "assets" / "frappe").symlink_to("/elsewhere")
	assert delta(base, full, out).changed == ["assets/frappe"]
	assert (out / "assets" / "frappe").readlink() == Path("/elsewhere")


def test_a_directory_that_full_removes_is_listed_once(trees):
	base, full, out = trees
	write(base / "apps" / "old" / "old" / "hooks.py", "")
	write(base / "sites" / "gone.txt", "")
	found = delta(base, full, out)
	assert found.removed == ["apps/old", "sites/gone.txt"]
	assert found.added == found.changed == []


def test_a_dangling_link_is_an_entry_like_any_other(trees):
	base, full, out = trees
	(full / "assets" / "dangling").symlink_to("/nowhere")
	(base / "assets" / "dangling-before").symlink_to("/nowhere")
	found = delta(base, full, out)
	assert found.added == ["assets/dangling"]
	assert found.removed == ["assets/dangling-before"]


def test_a_directory_that_becomes_a_file_is_removed_and_copied(trees):
	base, full, out = trees
	write(base / "sites" / "assets" / "assets.json", "{}")
	write(full / "sites" / "assets", "not a directory")
	found = delta(base, full, out)
	assert found.changed == ["sites/assets"]
	assert found.removed == ["sites/assets"]
	assert (out / "sites" / "assets").read_text(encoding="utf-8") == "not a directory"


def test_a_file_that_becomes_a_directory_is_removed_and_copied_with_its_entries(trees):
	base, full, out = trees
	(full / "sites" / "apps.txt").unlink()
	write(full / "sites" / "apps.txt" / "inner", "x")
	found = delta(base, full, out)
	assert found.changed == ["sites/apps.txt"]
	assert found.added == ["sites/apps.txt/inner"]
	assert found.removed == ["sites/apps.txt"]


def test_delta_needs_two_directories_and_a_new_output(trees, tmp_path):
	base, full, out = trees
	with pytest.raises(ValueError, match="is not a directory"):
		delta(base, tmp_path / "missing", out)
	(tmp_path / "link").symlink_to(base)
	with pytest.raises(ValueError, match="link is not a directory"):
		delta(tmp_path / "link", full, out)
	out.mkdir()
	with pytest.raises(FileExistsError):
		delta(base, full, out)


def test_the_summary_counts_the_paths_and_the_megabytes():
	found = Delta(added=["a", "b"], changed=["c"], removed=[], size=2_500_000)
	assert found.summary() == "2 added, 1 changed, 0 removed, 2.5 MB of files"


# image_layers, new_layers, table


def blob(layout: Path, document: dict) -> dict:
	"""Store document as a blob of the OCI layout and return a descriptor of it."""
	data = json.dumps(document).encode()
	digest = "sha256:" + format(len(list((layout / "blobs" / "sha256").glob("*"))), "064x")
	(layout / "blobs" / "sha256" / digest.removeprefix("sha256:")).write_bytes(data)
	return {"digest": digest, "size": len(data)}


def layout_with(tmp_path: Path, name: str, layers: list[tuple[str, int]], nested: bool = False) -> Path:
	layout = tmp_path / name
	(layout / "blobs" / "sha256").mkdir(parents=True)
	manifest = {"mediaType": MANIFEST, "layers": [{"digest": d, "size": s} for d, s in layers]}
	image = {"mediaType": MANIFEST, "platform": {"os": "linux", "architecture": "amd64"}}
	image |= blob(layout, manifest)
	descriptors = [image]
	if nested:
		attestation = {"mediaType": MANIFEST, "platform": {"os": "unknown", "architecture": "unknown"}}
		attestation |= blob(layout, {"mediaType": MANIFEST, "layers": []})
		descriptors = [{"mediaType": INDEX} | blob(layout, {"manifests": [image, attestation]})]
	(layout / "index.json").write_text(json.dumps({"manifests": descriptors}), encoding="utf-8")
	return layout


def test_image_layers_are_the_layers_of_the_one_image(tmp_path):
	layout = layout_with(tmp_path, "a", [("sha256:aa", 10), ("sha256:bb", 20)])
	assert image_layers(layout) == [Layer("sha256:aa", 10), Layer("sha256:bb", 20)]


def test_image_layers_follow_an_index_and_skip_attestations(tmp_path):
	layout = layout_with(tmp_path, "a", [("sha256:aa", 10)], nested=True)
	assert image_layers(layout) == [Layer("sha256:aa", 10)]


def test_a_layout_needs_exactly_one_image(tmp_path):
	layout = tmp_path / "empty"
	layout.mkdir()
	(layout / "index.json").write_text('{"manifests": []}', encoding="utf-8")
	with pytest.raises(ValueError, match="holds 0 images, not one"):
		image_layers(layout)


@pytest.mark.parametrize(("content", "message"), [("{", "is not valid JSON"), ("[]", "holds no JSON object")])
def test_the_index_is_a_json_object(tmp_path, content, message):
	(tmp_path / "index.json").write_text(content, encoding="utf-8")
	with pytest.raises(ValueError, match=message):
		image_layers(tmp_path)


def test_new_layers_are_those_the_first_image_lacks():
	before = [Layer("sha256:aa", 10), Layer("sha256:bb", 20)]
	after = [Layer("sha256:aa", 10), Layer("sha256:cc", 5)]
	assert new_layers(before, after) == [Layer("sha256:cc", 5)]


def test_the_table_names_each_layer_of_the_second_image():
	before = [Layer("sha256:" + "a" * 64, 1_000_000)]
	after = [Layer("sha256:" + "a" * 64, 1_000_000), Layer("sha256:" + "c" * 64, 250_000)]
	assert table(before, after) == (
		"| Layer | Digest | Compressed | In the first build |\n"
		"| ---: | --- | ---: | --- |\n"
		"| 1 | `aaaaaaaaaaaa` | 1.0 MB | yes |\n"
		"| 2 | `cccccccccccc` | 0.2 MB | no |\n"
	)
