"""Exercise the selection and promotion rules without a registry or credentials."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import release_images as release
from resolve_features import MACHINES


Member = release.Member
check = TestCase()
release.summary = Mock()
version = release.DEFAULT
daily = version + "-rolling-daily"
weekly = version + "-rolling-weekly"
core = dict(image="core-test", target="core", core="test", recipe="base")
plain = dict(image="test-desktop-zsh", target="workspace", core="test", recipe="zsh")
omz = dict(plain, image="test-desktop-zsh-omz", recipe="omz", features=["zsh", "oh-my-zsh"])
rows = [core, plain, omz]
amd, arm = release.ARCHES
base, parent, child, other, new, index = ["sha256:" + c * 64 for c in "123456"]
sources = {amd: base, arm: other}
parents = {amd: parent, arm: child}
sizes = {amd: 3554, arm: 3299}


def labels(row, digest, revision="old"):
    return {release.OCI + "base.digest": digest, release.RECIPE: row["recipe"],
            release.OCI + "source": release.SOURCE, release.OCI + "version": version,
            release.OCI + "revision": revision}


def ref(row, tag=daily):
    return f"{release.repo(row)}:{tag}"


def descriptor(arch, value):
    return {"platform": {"os": "linux", "architecture": arch}, "digest": value,
            "annotations": {release.SIZE_MB: str(sizes.get(arch, 1))}}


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
    assert value == index and members[arm] == Member(child, labels(core, other), sizes[arm])
with patch.object(release, "inspect", return_value=json.dumps([{"digest": parent}, config(amd)])):
    assert release.published("legacy") == (parent, {amd: Member(parent, labels(core, base))})
with patch.object(release, "inspect", return_value=json.dumps([manifest, {"linux/amd64": config(arm)}])):
    with check.assertRaisesRegex(ValueError, "Unexpected platform"):
        release.published("wrong")
with patch.object(release, "inspect", return_value=json.dumps({"manifests": [descriptor(amd, base)]})):
    with check.assertRaisesRegex(ValueError, "linux/arm64"):
        release.upstream("core")
with check.assertRaisesRegex(ValueError, "Duplicate"):
    release.platforms({"manifests": [descriptor(amd, parent)] * 2})
with patch.dict(manifest["manifests"][0]["annotations"], {release.SIZE_MB: "0"}):
    with check.assertRaisesRegex(ValueError, "Invalid uncompressed"):
        release.platforms(manifest)

state = {
    ref(core): (index, {a: Member(parents[a], labels(core, sources[a]), sizes[a]) for a in release.ARCHES}),
    ref(plain): (child, {a: Member(child, labels(plain, parents[a]), sizes[a]) for a in release.ARCHES}),
    ref(omz): (other, {a: Member(other, labels(omz, parents[a]), sizes[a]) for a in release.ARCHES}),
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
    legacy = {key: (parts[amd].digest, {amd: parts[amd]}) for key, (_, parts) in state.items()}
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
        for bad in (new, new + " -1", new + " 0", new + " 1.3", new + " 120 MB"):
            record.write_text(bad)
            with check.assertRaises(ValueError):
                release.prepare(jobs[1])
        record.write_text(f"{new} {sizes[arm]}\n")
        candidate = f"{release.repo(core)}@{new}"
        state[candidate] = (new, {arm: Member(new, labels(core, new))})
        with check.assertRaisesRegex(ValueError, "verified arm64 core"):
            release.prepare(jobs[1])
        state[candidate] = (new, {arm: Member(new, labels(core, new, "current"))})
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
            assert not release.publish(rows, targets)
            create.assert_called_once_with([*release.IMAGETOOLS, "create", "-t", ref(core),
                "--annotation", f"manifest-descriptor[linux/{amd}]:{release.SIZE_MB}={sizes[amd]}",
                f"{release.repo(core)}@{parent}",
                "--annotation", f"manifest-descriptor[linux/{arm}]:{release.SIZE_MB}={sizes[arm]}", candidate], check=True)
            with patch.dict(state[ref(core)][1], {amd: Member(parent, labels(core, base))}), \
                    patch.object(release, "legacy_size", return_value=sizes[amd]) as measure:
                assert release.publish(rows, targets)
                measure.assert_called_once_with(release.repo(core), state[ref(core)][1][amd], amd)
            wrong_size = descriptor(arm, new)
            wrong_size["annotations"][release.SIZE_MB] = "1"
            for bad in (descriptor(arm, child), wrong_size):
                inspect.return_value = json.dumps({"digest": index, "manifests": [descriptor(amd, parent), bad]})
                with check.assertRaisesRegex(RuntimeError, "digest or size mismatch"):
                    release.publish(rows, targets)
        del state[candidate]


# Refresh the catalog for new tags and newly supported CPUs, but not for digest changes.
with patch.dict(os.environ, GITHUB_SHA="current"), patch.object(release, "published", side_effect=read), \
        patch.object(release, "upstream", return_value=sources), patch.object(release.subprocess, "run"), \
        patch.object(release, "tested_image", side_effect=lambda _, tag, arch: (parents[arch], sizes[arch])), \
        patch.object(release, "inspect", return_value=json.dumps(manifest)):
    candidates = {f"{release.repo(core)}@{parents[a]}": (parents[a], {
        a: Member(parents[a], labels(core, sources[a], "current"))
    }) for a in release.ARCHES}
    for tag in ("develop", daily):
        with patch.dict(state, candidates, clear=True):
            assert release.publish([core], {tag: {core["image"]: list(release.ARCHES)}})
            members = {amd: Member(parent, labels(core, base), sizes[amd])}
            state[ref(core, tag)] = (parent, members)
            assert release.publish([core], {tag: {core["image"]: [arm]}})
            members[arm] = Member(other, labels(core, other), sizes[arm])
            assert not release.publish([core], {tag: {core["image"]: list(release.ARCHES)}})
            members[arm] = members[arm]._replace(size_mb=4500)
            assert release.publish([core], {tag: {core["image"]: [arm]}})


def move(repo, name, value):
    state[f"{repo}:{name}"] = next(item for item in state.values() if item[0] == value)


with patch.object(release, "published", side_effect=read), \
        patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag, True)[0]), \
        patch.object(release, "alias", side_effect=move) as alias:
    with patch.dict(state, {ref(omz): (child, {amd: Member(child, labels(omz, parent))})}):
        with check.assertRaisesRegex(ValueError, "Incomplete"):
            release.promote_weekly(rows, version)
    with patch.dict(state, {ref(omz): (child, {a: Member(child, labels(omz, parent)) for a in release.ARCHES})}):
        with check.assertRaisesRegex(ValueError, "inconsistent"):
            release.promote_weekly(rows, version)
    alias.assert_not_called()
    assert release.promote_weekly(rows, version)
    for row in rows:
        assert state[ref(row)] == state[ref(row, weekly)] == state[ref(row, "latest")]
    alias.reset_mock()
    assert not release.promote_weekly(rows, version)
    alias.assert_not_called()
    # The weekly tag already exists, but adding arm64 still requires a Pages refresh.
    state[ref(core, weekly)] = (parent, {amd: Member(parent, labels(core, base), sizes[amd])})
    assert release.promote_weekly(rows, version)
    assert state[ref(core, version + "-previous")][0] == parent
    state[ref(omz)] = (new, {a: Member(new, labels(omz, parents[a]), sizes[a]) for a in release.ARCHES})
    assert not release.promote_weekly(rows, version)
    assert read(ref(omz, version + "-previous"))[0] == other
    assert read(ref(omz, "latest"))[0] == new
    assert all(ref(row, version) not in state for row in rows)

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
        patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "plan_channel", return_value=[]) as channel, \
        patch.object(release, "output") as output, patch.object(release, "git") as omz_lookup:
    release.plan()
    assert channel.call_count == 1 + 2 * len(release.SUPPORTED)
    for supported in release.SUPPORTED:
        channel.assert_any_call(rows, supported, "stable")
        channel.assert_any_call(rows, supported, "daily")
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

# Stable is built from the versioned Kasm parent and holds each released recipe independently.
revision = release.git("rev-parse", "HEAD").decode().strip()
archived = release.released_recipes(revision)
assert archived == {r["image"]: r for r in release.select_images()}
with check.assertRaisesRegex(ValueError, "Untrusted"):
    release.released_recipes("main")

first, current = "a" * 40, "b" * 40
original = {row["image"]: row for row in rows}
stable = {}
for row in rows:
    value, parts = read(ref(row))
    stable[ref(row, version)] = (value, {
        arch: member._replace(labels={**member.labels, release.CHANNEL: version, release.OCI + "revision": first})
        for arch, member in parts.items()
    })
with patch.dict(os.environ, GITHUB_SHA=current, PUBLISH="true"), \
        patch.object(release, "published", side_effect=read), patch.object(release, "upstream", return_value=sources) as source, \
        patch.object(release, "released_recipes", return_value=original):
    jobs = release.plan_channel(rows, version, "stable")
    source.assert_called_once_with("kasmweb/core-test:" + version)
    assert len(jobs) == 6
    assert all(job["revision"] == current and job["tag"] == version for job in jobs)
    assert all(job["base"] == ref(core, version) for job in jobs if job["target"] == "workspace")
    # First publication refreshes Pages, and stable never targets a rolling tag.
    candidates = {f"{release.repo(core)}@{parents[a]}": (parents[a], {
        a: Member(parents[a], {**labels(core, sources[a], current), release.CHANNEL: version})
    }) for a in release.ARCHES}
    targets = {version: {core["image"]: list(release.ARCHES)}}
    with patch.dict(state, candidates), patch.object(release, "tested_image", side_effect=lambda _, tag, a: (parents[a], sizes[a])), \
            patch.object(release.subprocess, "run") as create, patch.object(release, "inspect", return_value=json.dumps(manifest)):
        assert release.publish([core], targets)
        create.assert_called_once()
        command = create.call_args.args[0]
        assert ref(core, version) in command and set(candidates).issubset(command)
        create.reset_mock()
        source.return_value = {amd: new, arm: other}
        with check.assertRaisesRegex(ValueError, "inconsistent"):
            release.publish([core], targets)
        create.assert_not_called()
        source.return_value = sources
    with patch.object(release, "output") as output, patch.object(release, "image_metadata", return_value=("Test", "Desc")), \
            patch.object(release, "select_images", return_value=rows), patch.object(release, "git", return_value=b"0"):
        release.prepare(jobs[0])
        output.assert_any_call("kasm_tag", version + "@" + base)
        output.assert_any_call("snapshot", "19700101T000000Z")
        with patch.dict(state, {f"{release.repo(core)}@{parent}": (parent, stable[ref(core, version)][1])}), \
                patch.object(release, "tested_image", return_value=(parent, sizes[amd])):
            release.prepare(dict(jobs[-2], core_revision=first, pins={"unreleased": "ignored"}))
            feature = json.loads(Path("features/oh-my-zsh/feature.json").read_text())
            output.assert_any_call("versions", {"oh-my-zsh": feature["version"] + " " + feature["sha256"]})
    with patch.dict(state, stable):
        edited = [core, plain, dict(omz, recipe="new")]
        extra = dict(plain, image="test-desktop-fish", recipe="fish")
        assert release.plan_channel(edited + [extra], version, "stable") == []
        jobs = release.plan_channel(edited, version, "stable", approve=True)
        assert [(j["image"], j["arch"], j["revision"]) for j in jobs] == [
            (omz["image"], a, current) for a in release.ARCHES]
        assert len(release.plan_channel(edited + [extra], version, "stable", approve=True)) == 4
        assert not release.plan_channel(rows, version, "stable", approve=True)
        source.return_value = {amd: base, arm: new}
        jobs = release.plan_channel(edited, version, "stable")
        assert [j["arch"] for j in jobs] == [arm] * 3
        assert [j["recipe"] for j in jobs] == ["base", "zsh", "omz"]
        assert all(j["revision"] == first for j in jobs)
        assert jobs[0]["digest"] == new and jobs[2]["core_revision"] == first
        source.return_value = sources
        with patch.dict(state[ref(core, version)][1][amd].labels, {release.CHANNEL: daily}):
            with check.assertRaisesRegex(ValueError, "legacy"):
                release.plan_channel(rows, version, "stable")
            migrated = release.plan_channel(rows, version, "stable", approve=True)
            assert any(j["image"] == core["image"] and j["arch"] == amd for j in migrated)
        with patch.dict(state, {ref(plain, version): (None, {})}):
            repaired = release.plan_channel(edited, version, "stable")
            assert [r["image"] for r in repaired] == [plain["image"]] * 2
            assert all(r["revision"] == first for r in repaired)
        for field, bad, error in [(release.OCI + "source", "other", "owner"),
                                  (release.CHANNEL, daily, "legacy"), (release.RECIPE, "changed", "recipe"),
                                  (release.OCI + "revision", current, "revisions")]:
            with patch.dict(state[ref(omz, version)][1][arm].labels, {field: bad}):
                with check.assertRaisesRegex(ValueError, error):
                    release.plan_channel(rows, version, "stable")

    with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch", MODE="release", VERSION=version), \
            patch.object(release, "select_images", return_value=rows), patch.object(release, "output") as output, \
            patch.object(release, "git") as external:
        release.plan()
        external.assert_not_called()
        output.assert_any_call("promote", "")
        output.assert_any_call("targets", {version: {row["image"]: list(release.ARCHES) for row in rows}})

example = {"name": "Example", "description": "Test", "category": "test", "version": "c" * 40, "sha256": "d" * 64,
           "source": {"type": "github-archive", "repository": "example/project", "ref": "main"}}

# One archive lookup per unique repository and branch, even across channels and features.
with TemporaryDirectory() as tmp, patch.object(release, "git", return_value=b"a"*40 + b" refs/heads/main") as lookup, \
        patch.object(release.subprocess, "check_output", return_value=b"archive") as download:
    cwd = Path.cwd()
    try:
        os.chdir(tmp)
        for name in ("a", "b", "static"):
            folder = Path("features", name)
            folder.mkdir(parents=True)
            (folder / "feature.json").write_text(json.dumps(example if name != "static" else {
                key: example[key] for key in ("name", "description", "category")}))
        jobs = [{"features": ["a", "b"]}, {"features": ["b"]}, {"features": ["static"]}]
        release.resolve_sources(jobs)
        lookup.assert_called_once()
        download.assert_called_once()
        pin = "a" * 40 + " " + hashlib.sha256(b"archive").hexdigest()
        assert jobs[0]["pins"] == {"a": pin, "b": pin}
        assert jobs[1]["pins"] == {"b": pin} and "pins" not in jobs[2]
    finally:
        os.chdir(cwd)

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "images").mkdir()
    resolver = shutil.copy("images/resolve_features.py", root / "images")
    recipe = root / "images/workspaces/example"
    variant = recipe / "variants/test/sample.txt"
    variant.parent.mkdir(parents=True)
    (recipe / "features.txt").write_text("settings\n")
    (root / "images/common").mkdir()
    (root / "images/common/settings.json").write_text('{"CODEUP_SHELL": {"default": "bash"}}')
    (root / "images/core/test").mkdir(parents=True)
    (root / "images/core/test/features.txt").write_text("base\n")
    variant.write_text("example\ntool\n")
    checksums = {amd: "e" * 64, arm: "f" * 64}
    settings = {key: example[key] for key in ("name", "description", "category")}
    for name, data in (("base", dict(settings, settings={"CODEUP_BASE": {"values": ["on"]}})), ("example", example), ("tool", dict(settings, version="1.2.3", sha256=checksums)), ("settings", dict(settings, shell="zsh"))):
        folder = root / "features" / name
        (folder / "files").mkdir(parents=True)
        (folder / "feature.json").write_text(json.dumps(data))
        (folder / "files/README.md").touch()
        for extra in ("README.md", "form.json", "start.sh", "session.sh", "test.sh"):
            (folder / extra).touch()
        if name not in ("settings", "base"):
            (folder / "install.sh").write_text(
                f'echo {name} "${{FEATURE_VERSION:-}}" "${{FEATURE_SHA256:-}}" "${{FEATURE_REPOSITORY:-}}"\n')
    env = dict(os.environ, FEATURE_VERSIONS=json.dumps({"example": pin}), APT_SNAPSHOT="")
    args = [sys.executable, "-B", resolver, "example", "test", "sample", "--stage"]

    def stage(name, **changes):
        return subprocess.run([*args, root / name], env=dict(env, **changes), capture_output=True, text=True)

    def installed(name):
        # The build mounts one layer at /features.
        script = (root / name / "variant/install.sh").read_text().replace("/features/", f"{root / name}/variant/")
        lines = subprocess.check_output(["bash", "-c", script], text=True).splitlines()
        return [line.rstrip() for line in lines if not line.startswith("Installing ")]

    assert stage("inputs").stdout.split() == ["settings", "example", "tool"]
    assert (root / "inputs/apt.conf").read_text() == ""
    tool = "tool 1.2.3 " + checksums[MACHINES[platform.machine()]]
    assert installed("inputs") == [f"example {pin} example/project", tool]
    # A feature without install.sh adds nothing to the build. Only build inputs reach the layers.
    assert (root / "inputs/shared/install.sh").read_text() == "set -eu\n"
    assert sorted(str(path.relative_to(root / "inputs/variant")) for path in (root / "inputs/variant").rglob("*")
                  if path.is_file()) == ["example/files/README.md", "example/install.sh", "install.sh",
                                         "tool/files/README.md", "tool/install.sh"]
    # The image gets the settings and session scripts of the core's features and its own, in order.
    session = root / "inputs/session"
    assert (session / "features.txt").read_text().split() == ["base", "settings", "example", "tool"]
    assert (session / "shells.txt").read_text() == "zsh\n"
    assert list(json.loads((session / "settings.json").read_text())) == ["CODEUP_SHELL", "CODEUP_BASE"]
    assert sorted(path.name for path in (session / "base").iterdir()) == ["session.sh", "start.sh"]
    assert all(os.access(path, os.X_OK) for path in session.glob("*/*.sh"))
    core_args = [sys.executable, "-B", resolver, "core", "test", "--stage", root / "core"]
    # A local build passes the workspace's pins to its core too.
    assert subprocess.check_output(core_args, env=env, text=True) == "base\n"
    assert (root / "core/session/features.txt").read_text() == "base\n"
    assert stage("local", FEATURE_VERSIONS="").returncode == 0
    assert installed("local") == [f"example {'c' * 40} {'d' * 64} example/project", tool]
    # A failing installer stops the build.
    (root / "local/variant/example/install.sh").write_text("exit 3\n")
    with check.assertRaises(subprocess.CalledProcessError):
        installed("local")
    assert stage("stable", APT_SNAPSHOT="20261224T010203Z").returncode == 0
    apt = (root / "stable/apt.conf").read_text()
    assert 'APT::Snapshot "20261224T010203Z"' in apt and "ports.ubuntu.com" in apt
    for changes, error in (
        ({"APT_SNAPSHOT": "latest"}, "Invalid APT snapshot"),
        ({"FEATURE_VERSIONS": json.dumps({"example": "bad"})}, "Invalid archive pin"),
        ({"FEATURE_VERSIONS": json.dumps({"tool": pin})}, "Invalid archive pin"),
        ({"FEATURE_VERSIONS": json.dumps({"other": pin})}, "must map known features"),
    ):
        invalid = stage("invalid", **changes)
        assert invalid.returncode and error in invalid.stderr, invalid.stderr
        shutil.rmtree(root / "invalid", ignore_errors=True)
    path = root / "features/tool/feature.json"
    path.write_text(json.dumps(dict(settings, settings={"CODEUP_BASE": {}})))
    assert "tool repeats the setting CODEUP_BASE" in stage("invalid").stderr
    shutil.rmtree(root / "invalid")
    path.write_text(json.dumps(dict(settings, version="1.2.3", sha256={"unknown": "e" * 64})))
    assert "Invalid sha256" in stage("invalid").stderr

# A stable build restores its released recipe after the current scripts have loaded their own copy.
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder in ("images", "features"):
        shutil.copytree(folder, root / folder)
    git = ["git", "-C", tmp, "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]

    def commit():
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "Fixture"], check=True)
        return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()

    subprocess.run([*git, "init", "-q"], check=True)
    resolver = root / "images/resolve_features.py"
    versions = root / "images/versions.json"
    latest = resolver.read_text(), versions.read_text()
    resolver.write_text("raise ImportError('An older resolver')\n")
    versions.write_text("{}\n")
    released = commit()
    resolver.write_text(latest[0])
    versions.write_text(latest[1])
    for added in ("images/common/added-later.sh", "features/zsh/added-later.sh"):
        (root / added).touch()
    head = commit()
    # Load the resolver from the fixture, as CI loads it from its own checkout.
    scripts = root / ".github/scripts"
    shutil.copytree(Path(release.__file__).parent, scripts)
    env = dict(os.environ, GITHUB_SHA=head, GITHUB_OUTPUT=str(root / "output"), PUBLISH="false")
    env.pop("GITHUB_STEP_SUMMARY", None)
    recipe = subprocess.check_output([sys.executable, "-B", "-c", (
        "import sys; sys.path.insert(0, '.github/scripts'); from release_images import released_recipes; "
        f"print(released_recipes('{released}')['core-ubuntu-noble']['recipe'])")], cwd=tmp, env=env, text=True).strip()
    job = dict(image="core-ubuntu-noble", target="core", core="ubuntu-noble", tag=version, version=version,
               arch=amd, revision=released, recipe=recipe)
    prepare = [sys.executable, "-B", str(scripts / "release_images.py"), "prepare"]
    subprocess.run(prepare, check=True, cwd=tmp, env=dict(env, JOB=json.dumps(job)), capture_output=True)
    assert resolver.read_text().startswith("raise ImportError") and versions.read_text() == "{}\n"
    assert not list(root.glob("*/*/added-later.sh"))
    # A retry starts from a new checkout. Unknown revisions never reach the build.
    subprocess.run([*git, "reset", "-q", "--hard"], check=True)
    untrusted = subprocess.run(prepare, cwd=tmp, env=dict(env, JOB=json.dumps(dict(job, revision="HEAD~1"))),
                               capture_output=True, text=True)
    assert untrusted.returncode and "Untrusted stable recipe" in untrusted.stderr

# Kasm 1.19.0 was first released on 24 Dec 2026, when features were in images/features/.
# These are the recipe labels of the images on Docker Hub. See legacy_images.py.
released = "57b4854ac5d34abea914f664739500bbbd10ae2f"
recipes = {
    "core-ubuntu-noble": "17de0584745ef5b1d52014c1652d333eb97f7b4488147ab8fddbe29d7e23a1aa",
    "ubuntu-noble-desktop-zsh": "d541c91d145d9adc9ef94813170a2969678ed9c2a3928f2929e5abb5ba4db3d9",
    "ubuntu-noble-desktop-zsh-omz": "6856e5ba0722df901c9f79e133f6e09e9507ea9b45fe62cf718f04865f6724b0",
}
assert {name: row["recipe"] for name, row in release.released_recipes(released).items()} == recipes
# The first revision with features/ had no features in the core. Its labels must stay valid too.
earlier = release.released_recipes("29ae6ca4aba341a686bbe0fd52a66ddb3b23afae")
assert {name: row["recipe"] for name, row in earlier.items()} == {
    "core-ubuntu-noble": "df7353a1f9f304fb5a0098352cea048a5efc346c3295d60671333bd3f239ad9d",
    "ubuntu-noble-desktop-zsh": "57bec006a57cb78ed2b714618c958f340877df7461df5f348264d1f8436c0d1a",
    "ubuntu-noble-desktop-zsh-omz": "6ee3804ac385495cb3685620ec53fc169d7351852c5d44cb290abe4ae4ea7240",
}
with TemporaryDirectory() as tmp:
    root = Path(tmp, "checkout")
    git = ["git", "-C", root, "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "clone", "-q", "--shared", ".", root], check=True)
    for folder in ("images", "features", ".github/scripts"):
        shutil.rmtree(root / folder, ignore_errors=True)
        shutil.copytree(folder, root / folder)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "Fixture"], check=True)
    head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    env = dict(os.environ, GITHUB_SHA=head, GITHUB_OUTPUT=str(root / "output"), PUBLISH="false")
    env.pop("GITHUB_STEP_SUMMARY", None)
    name = "ubuntu-noble-desktop-zsh-omz"
    job = dict(image=name, target="workspace", core="ubuntu-noble", workspace="desktop", variant="zsh-omz",
               tag=version, version=version, arch=amd, revision=released, recipe=recipes[name])
    subprocess.run([sys.executable, "-B", ".github/scripts/release_images.py", "prepare"],
                   check=True, cwd=root, env=dict(env, JOB=json.dumps(job)), capture_output=True)
    # The old build files are back unchanged and get the pin under the name they know.
    assert not (root / "features").exists()
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "diff", "--cached", "--quiet", released, "--", "images"], check=True)
    pins = json.loads(next(line for line in (root / "output").read_text().splitlines()
                           if line.startswith("versions=")).removeprefix("versions="))
    assert pins == {"prompts/oh-my-zsh": "85eb471f60886ff4344dc7ede65b247640ccb287 "
                                         "ce7c42a5ae3fdc5fc5942e2eb5cd6934c8263932bd0ce7ea56058285c5faa721"}
    plan = subprocess.check_output([sys.executable, "-B", "images/resolve_features.py", "desktop", "ubuntu-noble", "zsh-omz",
                                    "--stage", Path(tmp, "plan")], cwd=root, env=dict(env, FEATURE_VERSIONS=json.dumps(pins)), text=True)
    assert plan.split() == ["shells/zsh", "prompts/oh-my-zsh"]
