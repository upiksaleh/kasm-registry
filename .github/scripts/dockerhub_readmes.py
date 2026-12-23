"""Select Docker Hub overviews from the same recipes used for image builds."""

import json
import os
import subprocess
import sys
from pathlib import Path

from changed_images import batches, discover_images, git, image_metadata, recipe_file


def repositories():
    for row, _ in discover_images():
        recipe = recipe_file(row)
        folder = recipe.parents[2] if row["target"] == "workspace" else recipe.parent
        readme = folder / "README.md"
        if readme.exists() or readme.is_symlink():
            yield "kasm-" + row["image"], row, recipe, readme


def targets(before, after="HEAD"):
    changed = None
    if before and before != "0" * 40 and subprocess.call(["git", "cat-file", "-e", before]) == 0:
        changed = set(os.fsdecode(git("diff", "--no-renames", "--name-only", "-z", before, after)).split("\0"))
        if {".github/scripts/dockerhub_readmes.py", ".github/scripts/changed_images.py",
                ".github/workflows/sync-dockerhub-batch.yml", ".github/workflows/sync-dockerhub-readmes.yml"} & changed:
            changed = None
    return [name for name, _, recipe, readme in repositories()
            if changed is None or str(readme) in changed or str(recipe) in changed]


def metadata(repository):
    for name, row, _, path in repositories():
        if name == repository:
            return validate(name, row, path)
    raise ValueError(f"No recipe with a README for {repository}")


def validate(repository, row, path):
    if not path.is_file() or path.resolve() != path.absolute():
        raise ValueError(f"Missing or invalid Docker Hub README: {path}")
    content = path.read_bytes()
    if not content.decode("utf-8").strip() or len(content) > 25000:
        raise ValueError(f"Expected a nonempty README of at most 25000 bytes: {path}")
    _, description = image_metadata(row)
    if not description.strip() or len(description.encode("utf-8")) > 100:
        raise ValueError(f"Invalid Docker Hub short description for {repository}")
    return {"readme": str(path), "description": description}


if __name__ == "__main__":
    print(json.dumps(metadata(sys.argv[1]) if len(sys.argv) > 1 else batches(targets(os.environ.get("BEFORE")))))
