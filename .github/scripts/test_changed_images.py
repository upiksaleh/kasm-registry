import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from changed_images import batches, can_promote, changed_images, git, select_images
from resolve_features import load_feature, resolve_features


# Features without a variant never reach a build, so check them all here.
for folder in Path("features").iterdir():
    if folder.is_dir():
        load_feature(Path("."), folder.name)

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


def feature(name, *depends, **fields):
    data = {"name": name, "description": "Test", "category": "test", "depends": depends, **fields}
    file = Path("features", name, "feature.json")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data))
    return file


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

    # A core can have features of its own. Its desktops inherit them.
    before = snapshot()
    extra = feature("extra")
    features = Path("images/core/ubuntu-noble/features.txt")
    features.write_text("extra\n")
    noble["features"] = ["extra"]
    assert changed_images(before, snapshot()) == [noble]
    before = snapshot()
    extra.write_text(extra.read_text() + "\n")
    assert changed_images(before, snapshot()) == [noble]

    before = snapshot()
    workspace = Path("images/workspaces/desktop")
    variants = workspace / "variants/ubuntu-noble"
    variants.mkdir(parents=True)
    plain = variants / "zsh.txt"
    omz = variants / "zsh-omz.txt"
    common = workspace / "features.txt"
    (workspace / "Dockerfile").write_text("FROM scratch\n")
    common.write_text("")
    plain.write_text("zsh\n")
    omz.write_text("oh-my-zsh\n")

    feature("helm")
    feature("fish")
    zsh = feature("zsh")
    feature("oh-my-zsh", "zsh")
    children = [
        {"image": f"ubuntu-noble-desktop-{v}", "target": "workspace",
         "core": "ubuntu-noble", "workspace": "desktop", "variant": v}
        for v in ("zsh", "zsh-omz")
    ]
    children[0]["features"] = ["zsh"]
    children[1]["features"] = ["zsh", "oh-my-zsh"]
    assert changed_images(before, snapshot()) == children
    assert resolve_features(Path("."), "desktop", "ubuntu-noble", "zsh-omz") == (
        [], ["zsh", "oh-my-zsh"]
    )

    for path, expected in (
        ("../features/fish/install.sh", []),
        ("../features/zsh/install.sh", children),
        ("../features/zsh/test.sh", children),
        ("../features/helm/install.sh", []),
        ("../features/kubectl/install.sh", []),
        ("../features/oh-my-zsh/feature.json", children[1:]),
        ("../features/oh-my-zsh/install.sh", children[1:]),
        ("../features/oh-my-zsh/files/theme", children[1:]),
        ("../features/oh-my-zsh/files/README.md", children[1:]),
        ("../features/oh-my-zsh/README.md", []),
        ("../features/oh-my-zsh/form.json", []),
        ("../features/oh-my-zsh/session.sh", children[1:]),
        ("../features/extra/start.sh", [noble, *children]),
        ("../features/extra/form.json", []),
        ("common/form.json", []),
        ("common/settings.json", [other, noble, *children]),
        ("../features/README.md", []),
        ("core/ubuntu-noble/README.md", []),
        ("workspaces/desktop/README.md", []),
        ("common/README.md", []),
        ("desktop/README.md", [desktop]),
        ("core/ubuntu-noble/test.sh", [noble, *children]),
        ("common/entrypoint.sh", [other, noble, *children]),
        ("common/smoke-test.sh", [other, noble, *children]),
        ("versions.json", [other, noble, *children]),
        ("resolve_features.py", [noble, *children]),
        ("workspaces/desktop/test.sh", children),
        ("workspaces/desktop/files/theme", children),
        ("test-features.sh", [noble, *children]),
        ("workspaces/desktop/Dockerfile.dockerignore", children),
        ("workspaces/desktop/variants/ubuntu-noble/zsh.txt.bak", []),
    ):
        before = snapshot()
        file = Path("images", path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text((file.read_text() if file.exists() else "") + "\n")
        assert changed_images(before, snapshot()) == expected, path

    # Every image carries the installer of a feature that sessions can add, even when no list names it.
    before = snapshot()
    feature("kubectl", on_demand=True, version="1.0", sha256="a" * 64)
    assert changed_images(before, snapshot()) == [other, noble, *children]
    before = snapshot()
    Path("features/kubectl/README.md").touch()
    assert changed_images(before, snapshot()) == []
    feature("kubectl")
    assert changed_images(before, snapshot()) == []

    # Promotion runs from the original checkout after fetching the current branch.
    target = children[1]["image"]
    built = revision()
    git("update-ref", "HEAD", built)
    recipes = {r["image"]: r["recipe"] for r in select_images()}
    assert can_promote({target}, built, built)
    (workspace / "README.md").write_text("Documentation only\n")
    plain.write_text("fish\n")
    unrelated = revision(built)
    git("update-ref", "HEAD", unrelated)
    changed_recipes = {r["image"] for r in select_images() if recipes[r["image"]] != r["recipe"]}
    assert changed_recipes == {children[0]["image"]}
    assert can_promote({target}, built, unrelated)
    assert not can_promote(None, built, unrelated)
    assert not can_promote({target, children[0]["image"]}, built, unrelated)
    plain.write_text("zsh\n")
    original = zsh.read_text()
    zsh.write_text(original + "\n")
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
    omz.write_text("oh-my-zsh\n")
    assert not can_promote({target}, built, removed)

    before = snapshot()
    plain.write_text("zsh\nfish\n")
    assert changed_images(before, snapshot()) == [dict(children[0], features=["zsh", "fish"])]
    before = snapshot()
    Path("images/core/other/Dockerfile").unlink()
    plain.write_text("zsh\n")
    assert changed_images(before, snapshot()) == children[:1]

    # An indirect OMZ dependency must trigger the upstream revision step too.
    before = snapshot()
    feature("default-prompt", "oh-my-zsh", "zsh")
    omz.write_text("# Shell preferences\ndefault-prompt  # includes OMZ\n")
    children[1]["features"].append("default-prompt")
    assert changed_images(before, snapshot()) == children[1:]
    before = snapshot()
    common.write_text("helm\nzsh\n")
    plain.write_text("")
    for child in children:
        child["features"].insert(0, "helm")
    assert changed_images(before, snapshot()) == children
    assert resolve_features(Path("."), "desktop", "ubuntu-noble", "zsh-omz") == (
        ["helm", "zsh"], ["oh-my-zsh", "default-prompt"]
    )

    before = snapshot()
    feature("helm", version="4.0.0")
    assert changed_images(before, snapshot()) == children

    check = TestCase()
    for entry, error in (
        ("../common", "Invalid feature"),
        ("shells/zsh", "Invalid feature"),
        ("missing", "Missing or invalid features/missing/feature.json, required by .*zsh.txt"),
        ("zsh", "Duplicate feature"),
        ("fish\nfish", "Duplicate feature"),
        ("extra", "Duplicate feature"),
    ):
        plain.write_text(entry)
        with check.assertRaisesRegex(ValueError, error):
            changed_images(before, snapshot())

    plain.write_text("")
    feature("zsh", "oh-my-zsh")
    with check.assertRaisesRegex(ValueError, "zsh -> oh-my-zsh -> zsh"):
        changed_images(before, snapshot())
    commit, checksum = "a" * 40, "b" * 64
    archive = {"type": "github-archive", "repository": "example/project", "ref": "main"}
    for fields, error in (
        ({"depends": ["../common"]}, "Invalid depends"),
        ({"depends": ["fish", "fish"]}, "Invalid depends"),
        ({"without": "fish"}, "Invalid without"),
        ({"deps": ["fish"]}, "Unknown field deps"),
        ({"description": " "}, "Invalid description"),
        ({"category": "Shell"}, "Invalid category"),
        ({"version": 1}, "Invalid version"),
        ({"version": "1;id"}, "Invalid version"),
        ({"shell": "/bin/zsh"}, "Invalid shell"),
        ({"settings": []}, "Invalid settings"),
        *(({"settings": {key: {}}}, "Invalid setting name") for key in (
            "PATH", "CODEUP_x", "CODEUP_FORM_SUDO", "CODEUP_INSTALL_ZSH")),
        *(({"settings": {"CODEUP_TEST": setting}}, error) for setting, error in (
            ("on", "Expected an object"), ({"require": "x"}, "Unknown field require"), ({"default": True}, "Invalid default"),
            ({"values": []}, "Invalid values"), ({"values": ["a", "default"]}, "Invalid values"),
            ({"values": ["a"], "default": "b"}, "Invalid default"), ({"pattern": "[a-z]+", "default": "A"}, "Invalid default"),
            ({"pattern": "[a"}, "Invalid pattern"), ({"pattern": "[a", "default": "a"}, "Invalid pattern"),
            ({"file": "/etc/theme"}, "Invalid file"), ({"file": "themes/{value}"}, "Invalid file"),
            ({"switch": "CODEUP_SUDO"}, "Invalid switch"))),
        ({"sha256": checksum}, "Invalid sha256"),
        ({"version": "1.0", "sha256": {"x86_64": checksum}}, "Invalid sha256"),
        ({"version": "1.0", "sha256": checksum, "source": archive}, "A source needs a commit"),
        ({"version": commit, "sha256": {"amd64": checksum}, "source": archive}, "A source needs a commit"),
        *(({"on_demand": True, "version": "1.0", "sha256": checksum, **change}, error) for change, error in (
            ({"on_demand": False}, "Invalid on_demand"), ({"sha256": {}}, "Invalid sha256"),
            ({"depends": ["fish"], "shell": "zsh"}, "on_demand does not support depends, shell"),
            ({"settings": {"CODEUP_TEST": {}}}, "on_demand does not support settings"),
            ({"version": commit, "source": archive}, "on_demand does not support source"))),
        ({"on_demand": True}, "on_demand needs install.sh, version and sha256"),
        *(({"version": commit, "sha256": checksum, "source": dict(archive, **change)}, "Invalid source") for change in (
            {"repository": "../parent"}, {"repository": "http://invalid"}, {"ref": "a..b"}, {"type": "git"})),
    ):
        feature("zsh", **fields)
        with check.assertRaisesRegex(ValueError, error + ".* in features/zsh/feature.json"):
            load_feature(Path("."), "zsh")
    for content, error in (("{", "in features/zsh"), ("[]", "Expected an object"), ('{"name": "Zsh"}', "Missing field category, desc"),
                           ('{"name": "Zsh", "name": "Fish"}', "Duplicate field")):
        zsh.write_text(content)
        with check.assertRaisesRegex(ValueError, error):
            load_feature(Path("."), "zsh")
    zsh.unlink()
    zsh.symlink_to("../helm/feature.json")
    with check.assertRaisesRegex(ValueError, "Missing or invalid"):
        changed_images(before, snapshot())
    zsh.unlink()
    feature("zsh")
    plain.unlink()
    before = snapshot()
    omz.unlink()
    assert changed_images(before, snapshot()) == []

    Path("images/core-ubuntu-noble").mkdir()
    Path("images/core-ubuntu-noble/Dockerfile").touch()
    with check.assertRaisesRegex(ValueError, "Duplicate image name"):
        changed_images(before, snapshot())
