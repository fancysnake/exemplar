"""Business invariants: constants only mills read."""

import re
from pathlib import PurePosixPath

EXEMPLAR_TOML = PurePosixPath("exemplar.toml")
PYPROJECT_TOML = PurePosixPath("pyproject.toml")

# A reference held at a commit, with its release in a comment:
# `@<commit>  # v<version>`. Renovate rewrites both in each repository, so a
# whole-file bit matches at any commit and version. The group keeps the rest of
# the pin, spacing included, for the comparison.
COMMIT_PIN = re.compile(r"(?<=@)[0-9a-f]{40}( +# v)\d+(?:\.\d+)*$", re.MULTILINE)
