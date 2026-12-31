import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import changed_images as selector
from changed_images import batches, can_promote, changed_images, git, select_images
from resolve_features import load_feature, load_images, on_demand_features, resolve_features, session_features


# Features without an image never reach a build, so check them all here.
for folder in Path("features").iterdir():
    if folder.is_dir():
        load_feature(Path("."), folder.name)
load_images(Path("."))

assert batches([]) == []
matrix = [{"image": f"image-{i}"} for i in range(258)]
groups = [json.loads(batch["entries"]) for batch in batches(matrix)]
assert [len(group) for group in groups] == [256, 2]
assert groups[0] + groups[1] == matrix

# A missing repository is an answer. Any other failure stops the run.
with patch.object(selector, "urlopen") as urlopen, patch.object(selector.time, "sleep"):
    assert selector.repository_exists("kasm-test")
    urlopen.side_effect = HTTPError("", 404, "Not Found", None, None)
    assert not selector.repository_exists("kasm-test")
    urlopen.side_effect = [HTTPError("", 503, "Busy", None, None), URLError("timeout"), MagicMock()]
    assert selector.repository_exists("kasm-test")
    urlopen.side_effect = URLError("offline")
    with TestCase().assertRaisesRegex(RuntimeError, "offline"):
        selector.repository_exists("kasm-test")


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


def image(name, parent, *features, **fields):
    """Write an image and return the row that CI should make of it."""
    data = {"title": name, "description": "Test", "from": parent, **fields}
    folder = Path("images", name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "image.json").write_text(json.dumps(data))
    (folder / "features.txt").write_text("".join(item + "\n" for item in features))
    return {"image": name, "title": name, "description": "Test", "from": parent, "features": list(features)}


with TemporaryDirectory() as repo:
    os.chdir(repo)
    git("init", "-q")
    Path("common").mkdir()
    Path("common/Dockerfile").write_text("FROM scratch\n")
    noble = image("kasm-core-noble", "kasmweb/core-noble")
    before = snapshot()
    Path("README.md").touch()
    Path("images/removed/old").mkdir(parents=True)
    assert changed_images(before, snapshot()) == []
    other = image("kasm-core-other", "kasmweb/core-other")
    assert changed_images(before, snapshot()) == [other]

    # The images built on another one inherit its features.
    before = snapshot()
    extra = feature("extra")
    noble = image("kasm-core-noble", "kasmweb/core-noble", "extra")
    assert changed_images(before, snapshot()) == [noble]
    before = snapshot()
    extra.write_text(extra.read_text() + "\n")
    assert changed_images(before, snapshot()) == [noble]

    before = snapshot()
    for name in ("helm", "fish"):
        feature(name)
    zsh = feature("zsh")
    feature("oh-my-zsh", "zsh")
    children = [image("kasm-core-noble-zsh", "kasm-core-noble", "zsh"),
                image("kasm-core-noble-zsh-omz", "kasm-core-noble", "oh-my-zsh")]
    children[1]["features"] = ["zsh", "oh-my-zsh"]
    everything = [noble, *children, other]
    assert changed_images(before, snapshot()) == children
    assert resolve_features(Path("."), "kasm-core-noble-zsh-omz") == (["extra"], ["zsh", "oh-my-zsh"])

    for path, expected in (
        ("features/fish/install.sh", []),
        ("features/zsh/install.sh", children),
        ("features/zsh/test.sh", children),
        ("features/helm/install.sh", []),
        ("features/kubectl/install.sh", []),
        ("features/oh-my-zsh/feature.json", children[1:]),
        ("features/oh-my-zsh/install.sh", children[1:]),
        ("features/oh-my-zsh/files/theme", children[1:]),
        ("features/oh-my-zsh/files/README.md", children[1:]),
        ("features/oh-my-zsh/README.md", []),
        ("features/oh-my-zsh/form.json", []),
        ("features/oh-my-zsh/session.sh", children[1:]),
        ("features/extra/start.sh", [noble, *children]),
        ("features/extra/form.json", []),
        ("features/README.md", []),
        ("common/form.json", []),
        ("common/README.md", []),
        ("common/settings.json", everything),
        ("common/entrypoint.sh", everything),
        ("common/tests/desktop.sh", everything),
        ("common/versions.json", everything),
        ("images/kasm-core-noble/README.md", []),
        ("images/kasm-core-noble/test.sh", [noble, *children]),
        ("images/kasm-core-noble-zsh/README.md", []),
        ("images/kasm-core-noble-zsh/image.json", children[:1]),
        ("images/kasm-core-noble-zsh/files/theme", children[:1]),
    ):
        before = snapshot()
        file = Path(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text((file.read_text() if file.exists() else "") + "\n")
        assert changed_images(before, snapshot()) == expected, path

    # Every image carries the installer of a feature that sessions can add, even when no list names it.
    before = snapshot()
    feature("kubectl", on_demand=True, version="1.0", sha256="a" * 64)
    assert changed_images(before, snapshot()) == everything
    before = snapshot()
    Path("features/kubectl/README.md").touch()
    assert changed_images(before, snapshot()) == []
    # A feature in the image can turn it off there.
    root = Path.cwd()
    feature("locked", without=["kubectl"])
    assert session_features(root, ["locked"]) == ["locked"]
    assert [[item.name for item in on_demand_features(root, installed)] for installed in ([], ["locked"])] == [["kubectl"], []]
    feature("kustomize", "kubectl", on_demand=True).with_name("install.sh").touch()
    with TestCase().assertRaisesRegex(ValueError, "kubectl is turned off here"):
        on_demand_features(root, ["locked"])
    shutil.rmtree("features/kustomize")
    shutil.rmtree("features/locked")
    feature("kubectl")
    assert changed_images(before, snapshot()) == []

    # Promotion runs from the original checkout after fetching the current branch.
    plain, omz = (Path("images", row["image"], "features.txt") for row in children)
    target = children[1]["image"]
    built = revision()
    git("update-ref", "HEAD", built)
    recipes = {r["image"]: r["recipe"] for r in select_images()}
    assert can_promote({target}, built, built)
    omz.with_name("README.md").write_text("Documentation only\n")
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

    # A new Kasm version changes no recipe, so the released images stay valid.
    recipes = {r["image"]: r["recipe"] for r in select_images(revision=reverted)}
    Path("common/versions.json").write_text("{}")
    assert {r["image"]: r["recipe"] for r in select_images(revision=revision(reverted))} == recipes

    before = snapshot()
    plain.write_text("zsh\nfish\n")
    assert changed_images(before, snapshot()) == [dict(children[0], features=["zsh", "fish"])]
    plain.write_text("zsh\n")

    # An indirect OMZ dependency must trigger the upstream revision step too.
    before = snapshot()
    feature("default-prompt", "oh-my-zsh", "zsh")
    omz.write_text("# Shell preferences\ndefault-prompt  # includes OMZ\n")
    children[1]["features"].append("default-prompt")
    assert changed_images(before, snapshot()) == children[1:]

    # A feature of the parent is not installed again.
    before = snapshot()
    Path("images/kasm-core-noble/features.txt").write_text("extra\nzsh\n")
    plain.write_text("helm\n")
    noble["features"], children[0]["features"], children[1]["features"] = ["extra", "zsh"], ["helm"], ["oh-my-zsh", "default-prompt"]
    assert changed_images(before, snapshot()) == [noble, *children]
    before = snapshot()
    feature("helm", version="4.0.0")
    assert changed_images(before, snapshot()) == children[:1]

    check = TestCase()

    def rejects(error):
        with check.assertRaisesRegex(ValueError, error):
            changed_images(before, snapshot())

    for entry, error in (
        ("../common", "Invalid feature"),
        ("shells/zsh", "Invalid feature"),
        ("missing", "Missing or invalid features/missing/feature.json, required by .*kasm-core-noble-zsh/features.txt"),
        ("zsh", "Duplicate feature"),
        ("fish\nfish", "Duplicate feature"),
        ("extra", "Duplicate feature"),
    ):
        plain.write_text(entry)
        rejects(error)
    plain.write_text("")

    good = {"title": "Zsh", "description": "Test", "from": "kasm-core-noble"}
    file = plain.with_name("image.json")
    for change, error in (
        ({"title": ""}, "Invalid title"),
        ({"base": "kasm-core-noble"}, "Unknown field base"),
        ({"from": ["kasm-core-noble"]}, "Invalid from"),
        ({"from": "kasmweb/core-noble:1.19.0"}, "Only images that follow Kasm's versions start with kasm-"),
        ({"from": "kasmweb/core-noble/a"}, "Only an image from Kasm goes without a tag"),
        ({"from": "ghcr.io/example/desktop"}, "Only an image from Kasm goes without a tag"),
        ({"from": ""}, "Unknown image '' as from"),
        ({"from": "kasm-core-missing"}, "Unknown image 'kasm-core-missing'"),
        ({"from": "../images/kasm-core-noble"}, "Only an image from Kasm goes without a tag"),
        ({"from": "kasm-core-noble-zsh"}, "Unknown image"),
        ({"from": "kasm-core-noble-zsh-omz"}, "kasm-core-noble-zsh-omz is built on another image here"),
        ({"update": "weekly", "version": "1.0.0"}, "Unknown field update, version"),
        ({"from": "kasmweb/noble-desktop"}, "The folder of kasmweb/noble-desktop must be kasm-noble-desktop"),
        ({"from": "kasm-core-other"}, "The folder name must start with kasm-core-other-"),
    ):
        file.write_text(json.dumps({**good, **change}))
        rejects(error + ".* in images/kasm-core-noble-zsh/image.json")
    file.unlink()
    rejects("Missing or invalid .*kasm-core-noble-zsh/image.json")
    file.write_text(json.dumps(good))
    folder = Path("images/Kasm_Core")
    folder.mkdir()
    (folder / "image.json").touch()
    rejects("Invalid image name")
    (folder / "image.json").unlink()
    image("kasm-ubuntu-noble-desktop", "kasmweb/ubuntu-noble-desktop")
    image("kasm-ubuntu-noble-desktop-zsh", "kasm-ubuntu-noble-desktop", "zsh")
    rejects("Choose another name than kasm-ubuntu-noble-desktop-zsh")
    for name in ("kasm-ubuntu-noble-desktop", "kasm-ubuntu-noble-desktop-zsh"):
        for path in Path("images", name).iterdir():
            path.unlink()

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
            ({"without": ["fish"]}, "on_demand does not support without"),
            ({"shell": "fish"}, "needs the name of its feature"),
            ({"settings": {"CODEUP_TEST": {"file": "/opt/{value}"}}}, "needs a pattern for a setting with file"))),
        ({"on_demand": True, "version": "1.0"}, "on_demand needs install.sh, and sha256 for a version"),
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
    # An image with a name of its own can have its own Dockerfile, or a list of features for the shared one.
    before = snapshot()
    own = {"title": "Own", "description": "Test", "from": "ubuntu:24.04"}
    folder = Path("images/own")
    folder.mkdir()
    for name, content in (("image.json", json.dumps(own)), ("Dockerfile", "FROM base\n"), ("test.sh", "")):
        (folder / name).write_text(content)
    row = {"image": "own", **own, "features": []}
    assert changed_images(before, snapshot()) == [row]
    assert resolve_features(Path("."), "own") == ([], [])
    before = snapshot()
    Path("common/entrypoint.sh").write_text("changed\n")
    assert row not in changed_images(before, snapshot())
    before = snapshot()
    # A new Kasm version adds its channels to every image.
    Path("common/versions.json").write_text("changed\n")
    assert row in changed_images(before, snapshot())
    before = snapshot()
    (folder / "Dockerfile").write_text("FROM base AS desktop\n")
    assert changed_images(before, snapshot()) == [row]

    def rejects_own(error, base):
        (folder / "image.json").write_text(json.dumps({**own, "from": base}))
        rejects(error + ".* images/own/image.json")

    for base in ("ubuntu:24.04 --privileged", "UBUNTU:24.04", "docker-image://ubuntu:24.04", "ubuntu@sha256:" + "a" * 64):
        rejects_own("Invalid from", base)
    rejects_own("The Dockerfile in common/ builds every kasm- image and those on another one here", "kasm-core-noble")
    (folder / "features.txt").write_text("fish\n")
    rejects_own("The Dockerfile in common/ installs features", "ubuntu:24.04")
    (folder / "features.txt").unlink()
    (folder / "test.sh").unlink()
    rejects_own("An image with its own Dockerfile needs test.sh", "ubuntu:24.04")
    (folder / "Dockerfile").unlink()
    rejects_own("Unknown image 'ubuntu' as from", "ubuntu")
    (folder / "features.txt").write_text("fish\n")
    for base in ("kasmweb/noble-desktop:1.19.0", "kasmweb/noble-desktop", "ghcr.io/example/desktop:2", "registry.example.com:5000/a/b:v1.0_x"):
        (folder / "image.json").write_text(json.dumps({**own, "from": base}))
        assert changed_images(before, snapshot()) == [{**row, "from": base, "features": ["fish"]}]
    # Others here can be built on it too, and inherit its features.
    child = image("own-helm", "own", "helm")
    assert child in changed_images(before, snapshot())
    assert resolve_features(Path("."), "own-helm") == (["fish"], ["helm"])
    for path in Path("images/own-helm").iterdir():
        path.unlink()
    before = snapshot()
    Path("common/entrypoint.sh").write_text("changed again\n")
    assert "own" in [row["image"] for row in changed_images(before, snapshot())]
    dockerfile = file.with_name("Dockerfile")
    dockerfile.touch()
    rejects("The Dockerfile in common/ builds every kasm- image")
    dockerfile.unlink()

    omz_folder = omz.parent
    before = snapshot()
    for path in omz_folder.iterdir():
        path.unlink()
    assert changed_images(before, snapshot()) == []
