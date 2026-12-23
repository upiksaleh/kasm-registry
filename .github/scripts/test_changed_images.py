import os
from pathlib import Path
from tempfile import TemporaryDirectory

from changed_images import changed_images, git


def snapshot():
    git("add", "-A")
    return git("write-tree").decode().strip()


with TemporaryDirectory() as repo:
    os.chdir(repo)
    git("init", "-q")
    for name in ("desktop", "browser", "editor"):
        folder = Path("images", name)
        folder.mkdir(parents=True)
        (folder / "Dockerfile").write_text("FROM scratch\n")
    before = snapshot()

    Path("README.md").touch()
    Path("images/placeholder").mkdir()
    Path("images/placeholder/.gitkeep").touch()
    assert changed_images(before, snapshot()) == []

    Path("images/desktop/scripts").mkdir()
    Path("images/desktop/scripts/install tools.sh").touch()
    Path("images/desktop/.zshrc").touch()
    assert changed_images(before, snapshot()) == ["desktop"]

    Path("images/browser").rename("images/firefox")
    Path("images/editor/Dockerfile").unlink()
    assert changed_images(before, snapshot()) == ["desktop", "firefox"]
