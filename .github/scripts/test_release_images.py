"""Exercise the selection and promotion rules without a registry or credentials."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import release_images as release


check = TestCase()
release.summary = Mock()
version = release.DEFAULT
daily = version + "-rolling-daily"
weekly = version + "-rolling-weekly"
core = dict(image="core-test", target="core", core="test", recipe="base")
plain = dict(image="test-desktop-zsh", target="workspace", core="test", recipe="zsh")
omz = dict(plain, image="test-desktop-zsh-omz", recipe="omz", features=["shells/zsh", "prompts/oh-my-zsh"])
rows = [core, plain, omz]
base, parent, child, other = ["sha256:" + c * 64 for c in "1234"]


def labels(row, digest):
    return {release.OCI + "base.digest": digest, release.RECIPE: row["recipe"],
            release.OCI + "source": release.SOURCE, release.OCI + "version": version}


def ref(row, tag=daily):
    return f"{release.repo(row)}:{tag}"


for dockerfile in Path("images/core").glob("*/Dockerfile"):
    assert f"ARG KASM_TAG={version}" in dockerfile.read_text().splitlines(), dockerfile
manifest = {"manifests": [
    {"platform": {"os": "linux", "architecture": "arm64"}, "digest": other},
    {"platform": {"os": "linux", "architecture": "amd64"}, "digest": base},
]}
with patch.object(release, "inspect", return_value=json.dumps(manifest)):
    assert release.upstream("core") == base
    manifest["manifests"].pop()
with patch.object(release, "inspect", return_value=json.dumps(manifest)):
    with check.assertRaisesRegex(ValueError, "linux/amd64"):
        release.upstream("core")
with patch.object(release, "inspect", side_effect=[json.dumps({"digest": base}), "linux/arm64"]):
    with check.assertRaisesRegex(ValueError, "linux/amd64"):
        release.upstream("core")

state = {ref(core): (parent, labels(core, base)), ref(plain): (child, labels(plain, parent)),
         ref(omz): (other, labels(omz, parent))}


def read(tag):
    return state.get(tag, (None, {}))


with patch.object(release, "published", side_effect=read), patch.object(release, "upstream", return_value=base) as source:
    assert release.plan_channel(rows, version, "daily") == []
    source.assert_called_with("kasmweb/core-test:" + daily)
    assert len(release.plan_channel(rows, version, "develop")) == 3
    source.assert_called_with("kasmweb/core-test:" + weekly)
    jobs = release.plan_channel(rows, version, "daily", {omz["image"]}, force=True)
    assert len(jobs) == 1 and jobs[0]["image"] == omz["image"] and jobs[0]["digest"] == parent
    with patch.object(release, "output") as output, patch.object(release, "image_metadata", return_value=("Test", "Desc")):
        release.prepare(jobs[0])
        output.assert_any_call("context", f"docker-image://docker.io/{release.repo(core)}@{parent}")
        with patch.dict(state, {ref(core): (other, labels(core, base))}):
            with check.assertRaisesRegex(ValueError, "verified core"):
                release.prepare(jobs[0])
    jobs = release.plan_channel([core, plain, dict(omz, recipe="changed")], version, "daily")
    assert [r["image"] for r in jobs] == [omz["image"]]
    with patch.dict(state, {ref(omz): (None, {})}):
        assert [r["image"] for r in release.plan_channel(rows, version, "daily")] == [omz["image"]]
    source.return_value = other
    jobs = release.plan_channel(rows, version, "daily")
    assert [r["target"] for r in jobs] == ["core", "workspace", "workspace"]
    assert [r["digest"] for r in jobs] == [other, "", ""]
    assert "weekly" not in jobs[0]["base"]
    with patch.dict(os.environ, GITHUB_SHA="current"), patch.object(release, "output"), \
            patch.object(release, "image_metadata", return_value=("Test", "Desc")):
        with check.assertRaisesRegex(ValueError, "verified core"):
            release.prepare(jobs[1])
        built = labels(core, other)
        built[release.OCI + "revision"] = "current"
        with patch.dict(state, {ref(core): (parent, built)}):
            release.prepare(jobs[1])


def move(repo, name, value):
    state[f"{repo}:{name}"] = next(item for item in state.values() if item[0] == value)


with patch.object(release, "published", side_effect=read), \
        patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag)[0]), \
        patch.object(release, "alias", side_effect=move) as alias:
    with patch.dict(state, {ref(omz): (child, labels(omz, other))}):
        with check.assertRaisesRegex(ValueError, "inconsistent"):
            release.promote(rows, version, "weekly")
        alias.assert_not_called()
    assert release.promote(rows, version, "weekly")
    for row in rows:
        assert state[ref(row)] == state[ref(row, weekly)] == state[ref(row, "latest")]
    alias.reset_mock()
    assert not release.promote(rows, version, "weekly")
    alias.assert_not_called()
    assert release.promote(rows, version, "release")
    state[ref(omz)] = (base, labels(omz, parent))
    assert not release.promote(rows, version, "weekly")
    assert read(ref(omz, version + "-previous"))[0] == other
    assert read(ref(omz, "latest"))[0] == base
    with check.assertRaisesRegex(ValueError, "Stable tag already exists"):
        release.promote(rows, version, "release")
    assert read(ref(omz, version))[0] == other

with patch.dict(os.environ, GITHUB_EVENT_NAME="push", MODE="", VERSION="", PUBLISH="false"), \
        patch.object(release, "push_images", return_value=[plain]), \
        patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "output") as output, patch.object(release, "inspect") as registry:
    release.plan()
    registry.assert_not_called()
    output.assert_any_call("children", release.batches([dict(plain, tag="develop", version=version)]))

with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch", MODE="release", VERSION=""):
    with check.assertRaisesRegex(ValueError, "exact Kasm version"):
        release.plan()

with patch.dict(os.environ, GITHUB_EVENT_NAME="schedule", MODE="", SCHEDULE="15 19 * * 6", VERSION=""), \
        patch.object(release, "plan_channel", return_value=[]) as channel, \
        patch.object(release, "output") as output, patch.object(release, "git") as omz_lookup:
    release.plan()
    assert channel.call_count == 1 + len(release.SUPPORTED)
    output.assert_any_call("cores", [])
    output.assert_any_call("children", [])
    output.assert_any_call("promote", "weekly")
    omz_lookup.assert_not_called()

with patch.object(release.subprocess, "run") as run:
    run.return_value.stderr = "ERROR: test: not found"
    assert release.published("test") == (None, {})
    run.return_value.stderr = "unauthorized"
    with check.assertRaisesRegex(RuntimeError, "unauthorized"):
        release.published("test")

# One archive lookup per unique repository and branch, even across channels and features.
with TemporaryDirectory() as tmp, patch.object(release, "git", return_value=b"a"*40 + b" refs/heads/main") as lookup, \
        patch.object(release.subprocess, "check_output", return_value=b"archive") as download:
    cwd = Path.cwd()
    try:
        os.chdir(tmp)
        for name in ("shells/a", "tools/b", "tools/static"):
            folder = Path("images/features", name)
            folder.mkdir(parents=True)
            if name != "tools/static":
                (folder / "source.json").write_text(json.dumps({
                    "type": "github-archive", "repository": "example/project", "ref": "main"
                }))
        jobs = [{"features": ["shells/a", "tools/b"]}, {"features": ["tools/b"]}, {"features": ["tools/static"]}]
        release.resolve_sources(jobs)
        lookup.assert_called_once()
        download.assert_called_once()
        pin = "a" * 40 + " " + hashlib.sha256(b"archive").hexdigest()
        assert jobs[0]["pins"] == {"shells/a": pin, "tools/b": pin}
        assert jobs[1]["pins"] == {"tools/b": pin} and "pins" not in jobs[2]
        source = folder / "source.json"
        for bad in ("../parent", "http://invalid", "example/repo/other"):
            source.write_text(json.dumps({"type": "github-archive", "repository": bad, "ref": "main"}))
            with check.assertRaisesRegex(ValueError, "Invalid GitHub"):
                release.resolve_sources([jobs[2]])
    finally:
        os.chdir(cwd)

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    resolver = shutil.copy("images/resolve_features.py", root)
    recipe = root / "workspaces/example"
    variant = recipe / "variants/test/sample.txt"
    variant.parent.mkdir(parents=True)
    (recipe / "features.txt").touch()
    variant.write_text("tools/example\n")
    source = root / "features/tools/example/version.txt"
    source.parent.mkdir(parents=True)
    (source.parent / "setup.sh").touch()
    (source.parent / "test.sh").touch()
    (source.parent / "source.json").write_text(json.dumps({
        "type": "github-archive", "repository": "example/project", "ref": "main"
    }))
    original = b"local fallback\n"
    source.write_bytes(original)
    dest = Path(tmp) / "inputs"
    env = dict(os.environ, FEATURE_VERSIONS=json.dumps({"tools/example": pin}))
    args = [sys.executable, "-B", resolver, "example", "test", "sample", "--stage"]
    subprocess.run([*args, dest], check=True, env=env, capture_output=True)
    assert (dest / "variant/tools/example/version.txt").read_text() == pin + "\n"
    assert not list(dest.rglob("test.sh"))
    assert source.read_bytes() == original
    env["FEATURE_VERSIONS"] = json.dumps({"tools/example": "bad"})
    invalid = subprocess.run([*args, Path(tmp) / "invalid"], env=env, capture_output=True)
    assert invalid.returncode != 0 and b"Invalid archive pin" in invalid.stderr
