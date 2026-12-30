"""Print the main group of a poetry.lock as pip requirements with hashes.

Runs before exemplar is installed, so it imports the standard library only.
"""

# /// script
# requires-python = ">=3.14"
# dependencies = []
# ///

import sys
import tomllib
from pathlib import Path


def main() -> None:
    lock = tomllib.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for package in lock["package"]:
        if "main" not in package["groups"] or package["optional"]:
            continue
        # One string holds for every group; a table names each group's own.
        markers = package.get("markers", "")
        if isinstance(markers, dict):
            markers = markers.get("main", "")
        fields = [
            f"{package['name']}=={package['version']}",
            *([f"; {markers}"] if markers else []),
            *(f"--hash={file['hash']}" for file in package["files"]),
        ]
        sys.stdout.write(" ".join(fields) + "\n")


if __name__ == "__main__":
    main()
