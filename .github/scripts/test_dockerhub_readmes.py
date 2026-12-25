import json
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
    names = ["kasm-core-noble", "kasm-core-noble-bash", "kasm-core-noble-zsh"]
    core, bash, zsh = (Path("images", name) for name in names)

    def image(folder, parent, **fields):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "image.json").write_text(json.dumps({"title": "Test", "description": "A desktop", "from": parent, **fields}))
        (folder / "features.txt").touch()

    Path("common").mkdir()
    image(core, "kasmweb/core-noble", update="kasm")
    image(bash, core.name)
    for folder in (core, bash):
        (folder / "README.md").write_text("Overview")
    before = snapshot()
    Path("README.md").touch()
    assert targets(before, snapshot()) == []
    # An image without a README has no overview to publish.
    image(zsh, core.name, description="A new desktop")
    assert targets(before, snapshot()) == []
    (zsh / "README.md").write_text("Overview")
    assert targets(before, snapshot()) == names[2:]
    assert targets(None) == targets("0" * 40) == names
    assert metadata(names[2]) == {"readme": str(zsh / "README.md"), "description": "A new desktop"}
    before = snapshot()
    (core / "features.txt").write_text("\n")
    assert targets(before, snapshot()) == []
    readme = core / "README.md"
    readme.write_text("Core")
    image(bash, core.name, description="Another description")
    assert targets(before, snapshot()) == names[:2]
    before = snapshot()
    Path(".github/scripts").mkdir(parents=True)
    Path(".github/scripts/dockerhub_readmes.py").touch()
    assert targets(before, snapshot()) == names

    check = TestCase()
    image(zsh, core.name, description="é" * 51)
    with check.assertRaisesRegex(ValueError, "short description"):
        metadata(names[2])
    for content in (" ", "é" * 12501):
        readme.write_text(content)
        with check.assertRaises(ValueError):
            metadata(names[0])
    readme.unlink()
    readme.symlink_to((bash / "README.md").resolve())
    with check.assertRaises(ValueError):
        metadata(names[0])
