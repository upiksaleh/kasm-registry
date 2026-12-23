import json
import os
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


def changed_images(before, after):
    paths = git("diff", "--name-only", "--no-renames", "-z", before, after, "--", "images/")
    names = set()
    for path in os.fsdecode(paths).split("\0"):
        parts = path.split("/", 2)
        if len(parts) < 3:
            continue
        name = parts[1]
        folder = Path("images", name)
        dockerfile = folder / "Dockerfile"
        if folder.is_symlink() or dockerfile.is_symlink() or not dockerfile.is_file():
            continue
        if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", name):
            raise ValueError(f"Invalid image directory name: {name!r}")
        names.add(name)
    return sorted(names)


if __name__ == "__main__":
    before = os.environ["BEFORE"]
    default = os.environ["DEFAULT_BRANCH"]
    if before == "0" * 40:
        if os.environ["GITHUB_REF_NAME"] == default:
            before = git("hash-object", "-t", "tree", "/dev/null").decode().strip()
        else:
            before = git("merge-base", "HEAD", f"origin/{default}").decode().strip()
    elif subprocess.call(["git", "cat-file", "-e", before]) != 0:
        # A force push can leave the previous tip outside the checkout history.
        git("fetch", "--no-tags", "origin", before)
    print(json.dumps(changed_images(before, "HEAD")))
