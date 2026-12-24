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
amd, arm = release.ARCHES
base, parent, child, other, new, index = ["sha256:" + c * 64 for c in "123456"]
sources = {amd: base, arm: other}
parents = {amd: parent, arm: child}


def labels(row, digest, revision="old"):
    return {release.OCI + "base.digest": digest, release.RECIPE: row["recipe"],
            release.OCI + "source": release.SOURCE, release.OCI + "version": version,
            release.OCI + "revision": revision}


def ref(row, tag=daily):
    return f"{release.repo(row)}:{tag}"


def descriptor(arch, value):
    return {"platform": {"os": "linux", "architecture": arch}, "digest": value}


def config(arch):
    return {"os": "linux", "architecture": arch, "config": {"Labels": labels(core, sources[arch])}}


for dockerfile in Path("images/core").glob("*/Dockerfile"):
    assert f"ARG KASM_TAG={version}" in dockerfile.read_text().splitlines(), dockerfile
manifest = {"digest": index, "manifests": [descriptor(arm, child), descriptor(amd, parent),
                                            descriptor("unknown", other)]}
configs = {"linux/arm64": config(arm), "linux/amd64": config(amd)}
with patch.object(release, "inspect", return_value=json.dumps(manifest)):
    assert release.upstream("core") == parents
with patch.object(release, "inspect", return_value=json.dumps([manifest, configs])):
    value, members = release.published("core")
    assert value == index and members[arm] == (child, labels(core, other))
with patch.object(release, "inspect", return_value=json.dumps([{"digest": parent}, config(amd)])):
    assert release.published("legacy") == (parent, {amd: (parent, labels(core, base))})
with patch.object(release, "inspect", return_value=json.dumps([manifest, {"linux/amd64": config(arm)}])):
    with check.assertRaisesRegex(ValueError, "Unexpected platform"):
        release.published("wrong")
with patch.object(release, "inspect", return_value=json.dumps({"manifests": [descriptor(amd, base)]})):
    with check.assertRaisesRegex(ValueError, "linux/arm64"):
        release.upstream("core")
with check.assertRaisesRegex(ValueError, "Duplicate"):
    release.platforms({"manifests": [descriptor(amd, parent)] * 2})

state = {
    ref(core): (index, {a: (parents[a], labels(core, sources[a])) for a in release.ARCHES}),
    ref(plain): (child, {a: (child, labels(plain, parents[a])) for a in release.ARCHES}),
    ref(omz): (other, {a: (other, labels(omz, parents[a])) for a in release.ARCHES}),
}


def read(tag, optional=False):
    if optional:
        return state.get(tag, (None, {}))
    return state[tag]


with patch.object(release, "published", side_effect=read), patch.object(release, "upstream", return_value=sources) as source:
    assert release.plan_channel(rows, version, "daily") == []
    source.assert_called_with("kasmweb/core-test:" + daily)
    assert len(release.plan_channel(rows, version, "develop")) == 6
    source.assert_called_with("kasmweb/core-test:" + weekly)
    jobs = release.plan_channel(rows, version, "daily", {omz["image"]}, force=True)
    assert [(r["image"], r["arch"], r["digest"]) for r in jobs] == [
        (omz["image"], a, parents[a]) for a in release.ARCHES]
    jobs = release.plan_channel([core, plain, dict(omz, recipe="changed")], version, "daily")
    assert [r["image"] for r in jobs] == [omz["image"]] * 2
    with patch.dict(state, {ref(omz): (None, {})}):
        assert [r["image"] for r in release.plan_channel(rows, version, "daily")] == [omz["image"]] * 2

    # An existing single-platform release needs only the missing platform.
    legacy = {key: (parts[amd][0], {amd: parts[amd]}) for key, (_, parts) in state.items()}
    with patch.dict(state, legacy):
        jobs = release.plan_channel(rows, version, "daily")
        assert [(r["image"], r["arch"]) for r in jobs] == [(r["image"], arm) for r in rows]
    for changed in release.ARCHES:
        source.return_value = {**sources, changed: new}
        jobs = release.plan_channel(rows, version, "daily")
        assert [r["arch"] for r in jobs] == [changed] * 3
        assert [r["digest"] for r in jobs] == [new, "", ""]
        assert jobs[0]["base"] == "kasmweb/core-test:" + daily

    with TemporaryDirectory() as tmp, patch.dict(os.environ, RUNNER_TEMP=tmp, PUBLISH="true", GITHUB_SHA="current"), \
            patch.object(release, "output") as output, patch.object(release, "image_metadata", return_value=("Test", "Desc")):
        tested = Path(tmp, "tested")
        tested.mkdir()
        record = tested / f"{daily}-{arm}-core-test"
        with check.assertRaises(FileNotFoundError):
            release.prepare(jobs[1])
        record.write_text(new)
        candidate = f"{release.repo(core)}@{new}"
        state[candidate] = (new, {arm: (new, labels(core, new))})
        with check.assertRaisesRegex(ValueError, "verified arm64 core"):
            release.prepare(jobs[1])
        state[candidate] = (new, {arm: (new, labels(core, new, "current"))})
        release.prepare(jobs[1])
        output.assert_any_call("context", f"docker-image://docker.io/{release.repo(core)}@{new}")
        targets = {daily: {core["image"]: [arm], plain["image"]: [arm]}}
        with patch.object(release.subprocess, "run") as create, patch.object(release, "inspect") as inspect:
            with check.assertRaises(FileNotFoundError):
                release.publish(rows, targets)
            create.assert_not_called()
            targets = {daily: {core["image"]: [arm]}}
            inspect.return_value = json.dumps({"digest": index, "manifests": [
                descriptor(amd, parent), descriptor(arm, new)]})
            release.publish(rows, targets)
            create.assert_called_once_with([*release.IMAGETOOLS, "create", "-t", ref(core),
                                            f"{release.repo(core)}@{parent}", candidate], check=True)
            inspect.return_value = json.dumps(manifest)
            with check.assertRaisesRegex(RuntimeError, "Platform digest mismatch"):
                release.publish(rows, targets)
        del state[candidate]


def move(repo, name, value):
    state[f"{repo}:{name}"] = next(item for item in state.values() if item[0] == value)


with patch.object(release, "published", side_effect=read), \
        patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag, True)[0]), \
        patch.object(release, "alias", side_effect=move) as alias:
    with patch.dict(state, {ref(omz): (child, {amd: (child, labels(omz, parent))})}):
        with check.assertRaisesRegex(ValueError, "Incomplete"):
            release.promote(rows, version, "weekly")
    with patch.dict(state, {ref(omz): (child, {a: (child, labels(omz, parent)) for a in release.ARCHES})}):
        with check.assertRaisesRegex(ValueError, "inconsistent"):
            release.promote(rows, version, "weekly")
    alias.assert_not_called()
    assert release.promote(rows, version, "weekly")
    for row in rows:
        assert state[ref(row)] == state[ref(row, weekly)] == state[ref(row, "latest")]
    alias.reset_mock()
    assert not release.promote(rows, version, "weekly")
    alias.assert_not_called()
    # The weekly tag already exists, but adding arm64 still requires a Pages refresh.
    state[ref(core, weekly)] = (parent, {amd: (parent, labels(core, base))})
    assert release.promote(rows, version, "weekly")
    assert state[ref(core, version + "-previous")][0] == parent
    assert release.promote(rows, version, "release")
    state[ref(omz)] = (new, {a: (new, labels(omz, parents[a])) for a in release.ARCHES})
    assert not release.promote(rows, version, "weekly")
    assert read(ref(omz, version + "-previous"))[0] == other
    assert read(ref(omz, "latest"))[0] == new
    with check.assertRaisesRegex(ValueError, "Stable tag already exists"):
        release.promote(rows, version, "release")
    assert read(ref(omz, version))[0] == other

with patch.dict(os.environ, GITHUB_EVENT_NAME="push", MODE="", VERSION="", PUBLISH="false"), \
        patch.object(release, "push_images", return_value=[plain]), \
        patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "output") as output, patch.object(release, "inspect") as registry:
    release.plan()
    registry.assert_not_called()
    output.assert_any_call("children", release.batches([
        dict(plain, tag="develop", version=version, arch=a) for a in release.ARCHES]))
    output.assert_any_call("targets", {})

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
    assert release.published("test", optional=True) == (None, {})
    run.return_value.stderr = "unauthorized"
    with check.assertRaisesRegex(RuntimeError, "unauthorized"):
        release.published("test", optional=True)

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
