"""The version of the ERP-Germany image the site runs in. The Containerfile writes the build argument VERSION, which
also becomes the label org.opencontainers.image.version, into the environment as ERP_GERMANY_VERSION: the git tag of
a release such as v16.61.0-29, git describe for a build of another commit, dev for a build without the argument.
Outside an image, such as in a development bench, the variable is not set."""

import os
from collections.abc import Mapping

ENVIRONMENT = "ERP_GERMANY_VERSION"


def version(environ: Mapping[str, str] | None = None) -> str | None:
	"""The version of the image as its tag reads, 16.61.0-29 for v16.61.0-29; None outside an image."""
	value = (os.environ if environ is None else environ).get(ENVIRONMENT, "").strip()
	return value.removeprefix("v") or None
