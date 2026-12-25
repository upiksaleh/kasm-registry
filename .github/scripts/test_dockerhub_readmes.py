import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from changed_images import git
from dockerhub_readmes import metadata, repositories, targets, validate


def snapshot():
    git("add", "-A")
    return git("write-tree").decode().strip()


for name, row, _, path in repositories():
    validate(name, row, path)

with TemporaryDirectory() as repo:
    os.chdir(repo)
    git("init", "-q")
    core = Path("images/core/ubuntu-noble")
    desktop = Path("images/workspaces/desktop")
    variants = desktop / "variants/ubuntu-noble"
    variants.mkdir(parents=True)
    core.mkdir(parents=True)
    for folder in (core, desktop):
        (folder / "Dockerfile").write_text("FROM scratch\n")
        (folder / "README.md").write_text("Overview")
    (desktop / "features.txt").touch()
    (variants / "bash.txt").touch()
    core_name = "kasm-core-ubuntu-noble"
    children = ["kasm-ubuntu-noble-desktop-bash", "kasm-ubuntu-noble-desktop-fish"]
    before = snapshot()
    Path("README.md").touch()
    assert targets(before, snapshot()) == []
    feature = Path("features/fish/feature.json")
    feature.parent.mkdir(parents=True)
    feature.write_text('{"name": "Fish", "description": "Test", "category": "shell"}')
    fish = variants / "fish.txt"
    fish.write_text("# description: A new desktop\nfish\n")
    assert targets(before, snapshot()) == children[1:]
    assert targets(None) == targets("0" * 40) == [core_name, *children]
    assert metadata(children[1]) == {"readme": str(desktop / "README.md"), "description": "A new desktop"}
    assert metadata(children[0])["description"].startswith("Ubuntu Noble Desktop (Bash)")
    before = snapshot()
    (desktop / "README.md").write_text("All variants")
    assert targets(before, snapshot()) == children
    before = snapshot()
    readme = core / "README.md"
    readme.write_text("Core")
    assert targets(before, snapshot()) == [core_name]
    before = snapshot()
    Path(".github/scripts").mkdir(parents=True)
    Path(".github/scripts/dockerhub_readmes.py").touch()
    assert targets(before, snapshot()) == [core_name, *children]

    check = TestCase()
    fish.write_text("# description: " + "é" * 51)
    with check.assertRaisesRegex(ValueError, "short description"):
        metadata(children[1])
    for content in (" ", "é" * 12501):
        readme.write_text(content)
        with check.assertRaises(ValueError):
            metadata(core_name)
    readme.unlink()
    readme.symlink_to((desktop / "README.md").resolve())
    with check.assertRaises(ValueError):
        metadata(core_name)
