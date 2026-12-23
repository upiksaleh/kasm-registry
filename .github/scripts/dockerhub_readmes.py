"""Select Docker Hub overviews independently of Docker image builds."""

import json
import os
import subprocess
import sys
from pathlib import Path


DESKTOP = "images/workspaces/desktop/README.md"
REPOSITORIES = {
    "kasm-core-ubuntu-noble": (
        "images/core/ubuntu-noble/README.md",
        "Ubuntu Noble XFCE desktop and base image for Kasm 1.19 with Bash and runtime user settings.",
    ),
    "kasm-ubuntu-noble-desktop-zsh": (
        DESKTOP,
        "Ubuntu Noble XFCE desktop for Kasm 1.19 with Zsh and Ubuntu's default configuration.",
    ),
    "kasm-ubuntu-noble-desktop-zsh-omz": (
        DESKTOP,
        "Ubuntu Noble XFCE desktop for Kasm 1.19 with Zsh, Oh My Zsh and a selectable theme.",
    ),
}


def targets(before, after="HEAD"):
    # Manual runs, first pushes and unavailable force-push history refresh all overviews.
    if not before or before == "0" * 40 or subprocess.run(["git", "cat-file", "-e", before]).returncode:
        return list(REPOSITORIES)
    paths = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z", before, after])
    changed = set(os.fsdecode(paths).split("\0"))
    if {".github/scripts/dockerhub_readmes.py", ".github/workflows/sync-dockerhub-readmes.yml"} & changed:
        return list(REPOSITORIES)
    return [name for name, (readme, _) in REPOSITORIES.items() if readme in changed]


def metadata(repository):
    readme, description = REPOSITORIES[repository]
    path = Path(readme)
    if not path.is_file() or path.resolve() != path.absolute():
        raise ValueError(f"Missing or invalid Docker Hub README: {readme}")
    # Reject incomplete overviews before the action can truncate or clear them.
    content = path.read_bytes()
    if not content.decode("utf-8").strip() or len(content) > 25000:
        raise ValueError(f"Expected a nonempty README of at most 25000 bytes: {readme}")
    if not description.strip() or len(description.encode("utf-8")) > 100:
        raise ValueError(f"Invalid Docker Hub short description for {repository}")
    return {"readme": readme, "description": description}


if __name__ == "__main__":
    print(json.dumps(metadata(sys.argv[1]) if len(sys.argv) > 1 else targets(os.environ.get("BEFORE"))))
