import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from changed_images import git, select_images
from dockerhub_readmes import REPOSITORIES, metadata, targets


images = {"kasm-" + row["image"] for row in select_images(b"images/docker-bake.hcl")}
for repository in REPOSITORIES:
    assert repository in images, repository
    metadata(repository)


def snapshot():
    git("add", "-A")
    return git("write-tree").decode().strip()


with TemporaryDirectory() as repo:
    os.chdir(repo)
    git("init", "-q")
    before = snapshot()
    core = Path("images/core/ubuntu-noble/README.md")
    desktop = Path("images/workspaces/desktop/README.md")
    for path in (core, desktop):
        path.parent.mkdir(parents=True)

    assert targets(None) == targets("0" * 40) == list(REPOSITORIES)
    Path("README.md").touch()
    assert targets(before, snapshot()) == []
    core.write_text("Core")
    assert targets(before, snapshot()) == ["kasm-core-ubuntu-noble"]
    core_only = snapshot()
    desktop.write_text("Desktop")
    assert targets(core_only, snapshot()) == ["kasm-ubuntu-noble-desktop-zsh", "kasm-ubuntu-noble-desktop-zsh-omz"]
    assert targets(before, snapshot()) == list(REPOSITORIES)
    before = snapshot()
    Path(".github/scripts").mkdir(parents=True)
    Path(".github/scripts/dockerhub_readmes.py").touch()
    assert targets(before, snapshot()) == list(REPOSITORIES)

    check = TestCase()
    for content in (" ", "é" * 12501):
        core.write_text(content)
        with check.assertRaises(ValueError):
            metadata("kasm-core-ubuntu-noble")
    core.unlink()
    core.symlink_to(desktop.resolve())
    with check.assertRaises(ValueError):
        metadata("kasm-core-ubuntu-noble")
