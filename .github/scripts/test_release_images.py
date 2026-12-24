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


Member = release.Member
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
            pin = Path("images/features/prompts/oh-my-zsh/version.txt").read_text().strip()
            output.assert_any_call("versions", {"prompts/oh-my-zsh": pin})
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
    env = dict(os.environ, FEATURE_VERSIONS=json.dumps({"tools/example": pin}), APT_SNAPSHOT="")
    args = [sys.executable, "-B", resolver, "example", "test", "sample", "--stage"]
    subprocess.run([*args, dest], check=True, env=env, capture_output=True)
    assert (dest / "apt.conf").read_text() == ""
    env["APT_SNAPSHOT"] = "20261224T010203Z"
    stable_dest = root / "stable"
    subprocess.run([*args, stable_dest], check=True, env=env, capture_output=True)
    apt = (stable_dest / "apt.conf").read_text()
    assert 'APT::Snapshot "20261224T010203Z"' in apt and "ports.ubuntu.com" in apt
    invalid = subprocess.run([*args, root / "invalid-snapshot"], env=dict(env, APT_SNAPSHOT="latest"), capture_output=True)
    assert invalid.returncode and b"Invalid APT snapshot" in invalid.stderr
    assert (dest / "variant/tools/example/version.txt").read_text() == pin + "\n"
    assert not list(dest.rglob("test.sh"))
    assert source.read_bytes() == original
    env["FEATURE_VERSIONS"] = json.dumps({"tools/example": "bad"})
    invalid = subprocess.run([*args, Path(tmp) / "invalid"], env=env, capture_output=True)
    assert invalid.returncode != 0 and b"Invalid archive pin" in invalid.stderr

# A stable build restores its released recipe after the current scripts have loaded their own copy.
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    shutil.copytree("images", root / "images")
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
    (root / "images/common/added-later.sh").touch()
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
    assert not (root / "images/common/added-later.sh").exists()
    # A retry starts from a new checkout. Unknown revisions never reach the build.
    subprocess.run([*git, "reset", "-q", "--hard"], check=True)
    untrusted = subprocess.run(prepare, cwd=tmp, env=dict(env, JOB=json.dumps(dict(job, revision="HEAD~1"))),
                               capture_output=True, text=True)
    assert untrusted.returncode and "Untrusted stable recipe" in untrusted.stderr
