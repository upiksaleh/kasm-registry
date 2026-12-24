import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from changed_images import batches, can_promote, changed_images, git, resolve_features, select_images


assert batches([]) == []
matrix = [{"image": f"workspace-{i}"} for i in range(258)]
groups = [json.loads(batch["entries"]) for batch in batches(matrix)]
assert [len(group) for group in groups] == [256, 2]
assert groups[0] + groups[1] == matrix


def snapshot():
    git("add", "-A")
    return git("write-tree").decode().strip()


def revision(parent=None):
    parents = ["-p", parent] if parent else []
    return git("-c", "user.name=Test", "-c", "user.email=test@example.com",
               "commit-tree", snapshot(), *parents, "-m", "Fixture").decode().strip()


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
    desktop = {"image": "desktop", "target": "standalone"}
    assert changed_images(before, snapshot()) == [desktop]

    Path("images/browser").rename("images/firefox")
    Path("images/editor/Dockerfile").unlink()
    firefox = {"image": "firefox", "target": "standalone"}
    assert changed_images(before, snapshot()) == [desktop, firefox]

    before = snapshot()
    for distro in ("ubuntu-noble", "other"):
        folder = Path("images/core", distro)
        folder.mkdir(parents=True)
        (folder / "Dockerfile").write_text("FROM scratch\n")
    noble = {"image": "core-ubuntu-noble", "target": "core", "core": "ubuntu-noble"}
    other = {"image": "core-other", "target": "core", "core": "other"}
    assert changed_images(before, snapshot()) == [other, noble]

    before = snapshot()
    workspace = Path("images/workspaces/desktop")
    variants = workspace / "variants/ubuntu-noble"
    variants.mkdir(parents=True)
    plain = variants / "zsh.txt"
    omz = variants / "zsh-omz.txt"
    common = workspace / "features.txt"
    (workspace / "Dockerfile").write_text("FROM scratch\n")
    common.write_text("")
    plain.write_text("shells/zsh\n")
    omz.write_text("prompts/oh-my-zsh\n")

    def setup(feature, header=""):
        script = Path("images/features", feature, "setup.sh")
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(f"#!/bin/bash\n{header}set -eu\n")
        return script

    setup("tools/helm")
    zsh = setup("shells/zsh")
    setup("prompts/oh-my-zsh", "# deps: shells/zsh\n")
    children = [
        {"image": f"ubuntu-noble-desktop-{v}", "target": "workspace",
         "core": "ubuntu-noble", "workspace": "desktop", "variant": v}
        for v in ("zsh", "zsh-omz")
    ]
    children[0]["features"] = ["shells/zsh"]
    children[1]["features"] = ["shells/zsh", "prompts/oh-my-zsh"]
    assert changed_images(before, snapshot()) == children
    assert resolve_features(Path("images"), "desktop", "ubuntu-noble", "zsh-omz") == (
        [], ["shells/zsh", "prompts/oh-my-zsh"]
    )

    for path, expected in (
        ("features/shells/fish/setup.sh", []),
        ("features/shells/zsh/setup.sh", children),
        ("features/tools/helm/setup.sh", []),
        ("features/shells/zsh/test.sh", children),
        ("features/prompts/oh-my-zsh/source.json", children[1:]),
        ("features/tools/kubectl/setup.sh", []),
        ("features/tools/terraform/setup.sh", []),
        ("features/prompts/oh-my-zsh/setup.sh", children[1:]),
        ("features/prompts/oh-my-zsh/version.txt", children[1:]),
        ("features/prompts/oh-my-zsh/files/theme", children[1:]),
        ("features/prompts/oh-my-zsh/files/README.md", children[1:]),
        ("features/prompts/oh-my-zsh/README.md", []),
        ("core/ubuntu-noble/README.md", []),
        ("workspaces/desktop/README.md", []),
        ("common/README.md", []),
        ("desktop/README.md", [desktop]),
        ("core/ubuntu-noble/test.sh", [noble, *children]),
        ("common/entrypoint.sh", [other, noble, *children]),
        ("common/smoke-test.sh", [other, noble, *children]),
        ("versions.json", [other, noble, *children]),
        ("resolve_features.py", children),
        ("workspaces/desktop/test.sh", children),
        ("workspaces/desktop/files/theme", children),
        ("test-features.sh", children),
        ("workspaces/desktop/Dockerfile.dockerignore", children),
        ("workspaces/desktop/variants/ubuntu-noble/zsh.txt.bak", []),
    ):
        before = snapshot()
        file = Path("images", path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text((file.read_text() if file.exists() else "") + "# changed\n")
        assert changed_images(before, snapshot()) == expected, path

    # Promotion runs from the original checkout after fetching the current branch.
    target = children[1]["image"]
    built = revision()
    git("update-ref", "HEAD", built)
    recipes = {r["image"]: r["recipe"] for r in select_images()}
    assert can_promote({target}, built, built)
    (workspace / "README.md").write_text("Documentation only\n")
    plain.write_text("shells/fish\n")
    unrelated = revision(built)
    git("update-ref", "HEAD", unrelated)
    changed_recipes = {r["image"] for r in select_images() if recipes[r["image"]] != r["recipe"]}
    assert changed_recipes == {children[0]["image"]}
    assert can_promote({target}, built, unrelated)
    assert not can_promote(None, built, unrelated)
    assert not can_promote({target, children[0]["image"]}, built, unrelated)
    plain.write_text("shells/zsh\n")
    original = zsh.read_text()
    zsh.write_text(original + "# New shell\n")
    newer = revision(unrelated)
    git("update-ref", "HEAD", newer)
    changed_recipes = {r["image"] for r in select_images() if recipes[r["image"]] != r["recipe"]}
    assert changed_recipes == {children[0]["image"], target}
    zsh.write_text(original)
    reverted = revision(newer)
    assert not can_promote({target}, built, newer)
    assert not can_promote({target}, built, reverted)
    assert not can_promote({target}, reverted, built)
    omz.unlink()
    removed = revision(built)
    omz.write_text("prompts/oh-my-zsh\n")
    assert not can_promote({target}, built, removed)

    before = snapshot()
    plain.write_text("shells/zsh\nshells/fish\n")
    assert changed_images(before, snapshot()) == [dict(children[0], features=["shells/zsh", "shells/fish"])]
    before = snapshot()
    Path("images/core/other/Dockerfile").unlink()
    plain.write_text("shells/zsh\n")
    assert changed_images(before, snapshot()) == children[:1]

    # An indirect OMZ dependency must trigger the upstream revision step too.
    before = snapshot()
    setup("defaults/prompt", "# deps: prompts/oh-my-zsh shells/zsh\n")
    omz.write_text("# Shell preferences\ndefaults/prompt  # includes OMZ\n")
    children[1]["features"].append("defaults/prompt")
    assert changed_images(before, snapshot()) == children[1:]
    before = snapshot()
    common.write_text("tools/helm\nshells/zsh\n")
    plain.write_text("")
    for child in children:
        child["features"].insert(0, "tools/helm")
    assert changed_images(before, snapshot()) == children
    assert resolve_features(Path("images"), "desktop", "ubuntu-noble", "zsh-omz") == (
        ["tools/helm", "shells/zsh"], ["prompts/oh-my-zsh", "defaults/prompt"]
    )

    before = snapshot()
    setup("tools/helm", "# Shared tool update\n")
    assert changed_images(before, snapshot()) == children

    check = TestCase()
    for feature, error in (
        ("../common", "Invalid feature"),
        ("tools/missing", "Missing or invalid"),
        ("shells/zsh", "Duplicate feature"),
        ("shells/fish\nshells/fish", "Duplicate feature"),
    ):
        plain.write_text(feature)
        with check.assertRaisesRegex(ValueError, error):
            changed_images(before, snapshot())

    plain.write_text("")
    setup("shells/zsh", "# deps: prompts/oh-my-zsh\n")
    with check.assertRaisesRegex(ValueError, "shells/zsh -> prompts/oh-my-zsh -> shells/zsh"):
        changed_images(before, snapshot())
    setup("shells/zsh", "# deps: ../common\n")
    with check.assertRaisesRegex(ValueError, "Invalid feature"):
        changed_images(before, snapshot())
    zsh.unlink()
    zsh.symlink_to("../../tools/helm/setup.sh")
    with check.assertRaisesRegex(ValueError, "Missing or invalid"):
        changed_images(before, snapshot())
    zsh.unlink()
    setup("shells/zsh")
    plain.unlink()
    before = snapshot()
    omz.unlink()
    assert changed_images(before, snapshot()) == []

    Path("images/core-ubuntu-noble").mkdir()
    Path("images/core-ubuntu-noble/Dockerfile").touch()
    with check.assertRaisesRegex(ValueError, "Duplicate image name"):
        changed_images(before, snapshot())
