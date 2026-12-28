"""Exercise the selection and promotion rules without a registry or credentials."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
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
core = {"image": "kasm-core-test", "from": "kasmweb/core-test", "recipe": "base", "features": []}
plain = {"image": "kasm-core-test-zsh", "from": "kasm-core-test", "recipe": "zsh", "features": ["zsh"]}
omz = dict(plain, image="kasm-core-test-zsh-omz", recipe="omz", features=["zsh", "oh-my-zsh"])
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

@contextmanager
def held_back(reason, *names):
    """Expect the given images to keep their tags, with this reason, and no error for the others."""
    release.failures.clear()
    with patch.object(release, "print", create=True) as error:
        yield
    check.assertEqual(release.failures, list(names))
    check.assertRegex(error.call_args.args[0], reason)
    release.failures.clear()


family = ", ".join(row["image"] for row in rows)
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
            patch.object(release, "output"):
        tested = Path(tmp, "tested")
        tested.mkdir()
        record = tested / f"{daily}-{arm}-{core['image']}"
        with check.assertRaises(FileNotFoundError):
            release.prepare(jobs[1])
        for bad in (new, new + " -1", new + " 0", new + " 1.3", new + " 120 MB"):
            record.write_text(bad)
            with check.assertRaises(ValueError):
                release.prepare(jobs[1])
        record.write_text(f"{new} {sizes[arm]}\n")
        candidate = f"{release.repo(core)}@{new}"
        state[candidate] = (new, {arm: Member(new, labels(core, new))})
        with check.assertRaisesRegex(ValueError, "verified arm64 parent"):
            release.prepare(jobs[1])
        state[candidate] = (new, {arm: Member(new, labels(core, new, "current"))})
        release.prepare(jobs[1])
        bake = json.loads(Path(tmp, "bake.json").read_text())["target"]
        assert {target["contexts"]["base"] for target in bake.values()} == {f"docker-image://{ref(core)}@{new}"}
        targets = {daily: {core["image"]: [arm], plain["image"]: [arm]}}
        with patch.object(release, "read_registry") as create, patch.object(release, "push_index", return_value=index) as push:
            with held_back("a build or its tests failed", family):
                assert release.publish(rows, targets) == (set(), False)
            create.assert_not_called()
            targets = {daily: {core["image"]: [arm]}}
            joined = json.dumps({"manifests": [descriptor(amd, parent), descriptor(arm, new)]}).encode()
            create.return_value = (0, joined + b"\n", "")
            assert release.publish(rows, targets) == ({core["image"]}, False)
            create.assert_called_once_with("create", "--dry-run", "-t", ref(core),
                "--annotation", f"manifest-descriptor[linux/{amd}]:{release.SIZE_MB}={sizes[amd]}",
                f"{release.repo(core)}@{parent}",
                "--annotation", f"manifest-descriptor[linux/{arm}]:{release.SIZE_MB}={sizes[arm]}", candidate)
            push.assert_called_once_with(release.repo(core), daily, joined)
            push.reset_mock()
            with patch.dict(state[ref(core)][1], {amd: Member(parent, labels(core, base))}), \
                    patch.object(release, "legacy_size", return_value=sizes[amd]) as measure:
                assert release.publish(rows, targets)[1]
                measure.assert_called_once_with(release.repo(core), state[ref(core)][1][amd], amd)
            push.reset_mock()
            wrong_size = descriptor(arm, new)
            wrong_size["annotations"][release.SIZE_MB] = "1"
            for bad in (descriptor(arm, child), wrong_size):
                create.return_value = (0, json.dumps({"manifests": [descriptor(amd, parent), bad]}).encode(), "")
                with check.assertRaisesRegex(RuntimeError, "digest or size mismatch"):
                    release.publish(rows, targets)
            create.return_value = (1, b"", "toomanyrequests")
            with check.assertRaisesRegex(RuntimeError, "Cannot join.*toomanyrequests"):
                release.publish(rows, targets)
            push.assert_not_called()
        del state[candidate]


# Read without the account, which has a limit, unless the repository is private.
def answer(code, error=""):
    return Mock(returncode=code, stdout=b"content\n", stderr=error.encode())


login = {"DOCKER_CONFIG": "login", "DOCKERHUB_USERNAME": "user", "DOCKERHUB_TOKEN": "token"}
with patch.dict(os.environ, login), patch.object(release.subprocess, "run") as run:
    for results, reads, expected in (([answer(0)], 1, "content"), ([answer(1, "insufficient_scope"), answer(0)], 2, "content"),
                                     ([answer(1, "manifest unknown")], 1, None)):
        run.reset_mock()
        run.side_effect = results
        assert release.inspect("private", "format", optional=True) == expected
        assert run.call_count == reads
        assert run.call_args_list[0].kwargs["env"]["DOCKER_CONFIG"] == release.signed_out().name != "login"
    assert os.listdir(release.signed_out().name) == []
    run.side_effect = [answer(1, "toomanyrequests")] * 2
    with check.assertRaisesRegex(RuntimeError, "toomanyrequests"):
        release.inspect("limited", "format", optional=True)

content = json.dumps({"mediaType": "application/vnd.oci.image.index.v1+json"}).encode()
value = "sha256:" + hashlib.sha256(content).hexdigest()
with patch.dict(os.environ, login), patch.object(release, "read_registry", return_value=(0, content, "")), \
        patch.object(release, "request") as request:
    request.side_effect = [({}, b'{"token": "push"}'), ({"Docker-Content-Digest": value}, b"")]
    release.alias("codeupid/test", weekly, value)
    call = request.call_args
    assert call.args == (f"{release.REGISTRY}/v2/codeupid/test/manifests/{weekly}",)
    assert call.kwargs["method"] == "PUT" and call.kwargs["data"] == content
    assert call.kwargs["headers"] == {"Authorization": "Bearer push", "Content-Type": "application/vnd.oci.image.index.v1+json"}
    request.side_effect = [({}, b'{"token": "push"}'), ({"Docker-Content-Digest": index}, b"")]
    with check.assertRaisesRegex(RuntimeError, "Digest mismatch"):
        release.alias("codeupid/test", weekly, value)
    request.reset_mock()
    with check.assertRaisesRegex(RuntimeError, "Unexpected content"):
        release.alias("codeupid/test", weekly, index)
    request.assert_not_called()


# Refresh the catalog for new tags and newly supported CPUs, but not for digest changes.
with patch.dict(os.environ, GITHUB_SHA="current"), patch.object(release, "published", side_effect=read), \
        patch.object(release, "upstream", return_value=sources), patch.object(release, "push_index"), \
        patch.object(release, "tested_image", side_effect=lambda _, tag, arch: (parents[arch], sizes[arch])), \
        patch.object(release, "read_registry", return_value=(0, json.dumps(manifest).encode(), "")):
    candidates = {f"{release.repo(core)}@{parents[a]}": (parents[a], {
        a: Member(parents[a], labels(core, sources[a], "current"))
    }) for a in release.ARCHES}
    for tag in ("develop", daily):
        with patch.dict(state, candidates, clear=True):
            assert release.publish([core], {tag: {core["image"]: list(release.ARCHES)}})[1]
            members = {amd: Member(parent, labels(core, base), sizes[amd])}
            state[ref(core, tag)] = (parent, members)
            assert release.publish([core], {tag: {core["image"]: [arm]}})[1]
            members[arm] = Member(other, labels(core, other), sizes[arm])
            assert not release.publish([core], {tag: {core["image"]: list(release.ARCHES)}})[1]
            members[arm] = members[arm]._replace(size_mb=4500)
            assert release.publish([core], {tag: {core["image"]: [arm]}})[1]


def move(repo, name, value):
    state[f"{repo}:{name}"] = next(item for item in state.values() if item[0] == value)


with patch.object(release, "published", side_effect=read), \
        patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag, True)[0]), \
        patch.object(release, "alias", side_effect=move) as alias:
    with patch.dict(state, {ref(omz): (child, {amd: Member(child, labels(omz, parent))})}):
        with held_back("Incomplete", family):
            assert not release.promote_weekly(rows, version)
    with patch.dict(state, {ref(omz): (child, {a: Member(child, labels(omz, parent)) for a in release.ARCHES})}):
        with held_back("inconsistent", family):
            assert not release.promote_weekly(rows, version)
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

# A new image gets its first weekly tag from its own daily build. The weekly tags of the others stay.
with patch.object(release, "published", side_effect=read), \
        patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag, True)[0]), \
        patch.object(release, "alias", side_effect=move) as alias, \
        patch.dict(state, {ref(core, weekly): (new, {}), ref(plain, weekly): (new, {})}):
    for tag in (weekly, "latest"):
        state.pop(ref(omz, tag), None)
    assert release.new_images(rows) == [omz["image"]]
    state[ref(omz)] = (other, {a: Member(other, labels(omz, parents[a]), sizes[a]) for a in release.ARCHES})
    assert release.promote_weekly(rows, version, [omz["image"]])
    assert [call.args for call in alias.call_args_list] == [
        (release.repo(omz), weekly, other), (release.repo(omz), "latest", other)]
    assert release.new_images(rows) == []
    # It still has to be built on the tested daily parent.
    state[ref(omz)] = (new, {a: Member(new, labels(omz, new), sizes[a]) for a in release.ARCHES})
    with held_back("inconsistent", family):
        release.promote_weekly(rows, version, [omz["image"]])

with patch.dict(os.environ, GITHUB_EVENT_NAME="push", MODE="", VERSION="", PUBLISH="false"), \
        patch.object(release, "push_images", return_value=[plain]), \
        patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "output") as output, patch.object(release, "inspect") as registry:
    release.plan()
    registry.assert_not_called()
    output.assert_any_call("children", release.batches([
        {**{key: plain[key] for key in ("image", "from", "recipe")}, "tag": "develop", "version": version, "arch": a}
        for a in release.ARCHES]))
    output.assert_any_call("targets", {})

with patch.dict(os.environ, GITHUB_EVENT_NAME="workflow_dispatch", MODE="release", VERSION="", PUBLISH="false"):
    with check.assertRaisesRegex(ValueError, "exact Kasm version"):
        release.plan()

with patch.dict(os.environ, GITHUB_EVENT_NAME="schedule", MODE="", SCHEDULE="15 19 * * 6", VERSION="", PUBLISH="false"), \
        patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "plan_channel", return_value=[]) as channel, \
        patch.object(release, "output") as output, patch.object(release, "git") as omz_lookup:
    release.plan()
    assert channel.call_count == 1 + 2 * len(release.SUPPORTED)
    for supported in release.SUPPORTED:
        channel.assert_any_call(rows, supported, "stable")
        channel.assert_any_call(rows, supported, "daily")
    output.assert_any_call("bases", [])
    output.assert_any_call("children", [])
    output.assert_any_call("promote", "weekly")
    omz_lookup.assert_not_called()

with patch.object(release.subprocess, "run") as run:
    run.return_value.stderr = b"ERROR: test: not found"
    assert release.published("test", optional=True) == (None, {})
    run.return_value.stderr = b"unauthorized"
    with check.assertRaisesRegex(RuntimeError, "unauthorized"):
        release.published("test", optional=True)
    # The first push creates a repository. Until then Docker Hub can refuse to read it.
    run.return_value.stderr = (b"ERROR: pull access denied, repository does not exist or may require authorization: "
                               b"server message: insufficient_scope: authorization failed")
    with patch.object(release, "repository_exists", return_value=False) as exists:
        assert release.published("codeupid/kasm-test:develop", optional=True) == (None, {})
        exists.assert_called_once_with("kasm-test")
        with check.assertRaisesRegex(RuntimeError, "insufficient_scope"):
            release.published("codeupid/kasm-test:develop")
        exists.return_value = True
        with check.assertRaisesRegex(RuntimeError, "insufficient_scope"):
            release.published("codeupid/kasm-test:develop", optional=True)

# Docker Hub lists a new repository after a moment. A private one is an error, because nobody could install it.
with patch.object(release.time, "sleep") as sleep, patch.object(release, "print", create=True) as error:
    with patch.object(release, "repository_exists", side_effect=[True, False, False, True]):
        assert release.check_public(["old", "new"]) == []
    assert sleep.call_count == 2
    error.assert_not_called()
    with patch.object(release, "repository_exists", side_effect=lambda name: name != "hidden"):
        assert release.check_public(["hidden", "old"]) == ["hidden"]
    assert error.call_args.args[0].startswith("::error::codeupid/hidden was published, but it is private")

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
    assert all(job["base"] == ref(core, version) for job in jobs if not release.is_base(job))
    # First publication refreshes Pages, and stable never targets a rolling tag.
    candidates = {f"{release.repo(core)}@{parents[a]}": (parents[a], {
        a: Member(parents[a], {**labels(core, sources[a], current), release.CHANNEL: version})
    }) for a in release.ARCHES}
    targets = {version: {core["image"]: list(release.ARCHES)}}
    with patch.dict(state, candidates), patch.object(release, "tested_image", side_effect=lambda _, tag, a: (parents[a], sizes[a])), \
            patch.object(release, "push_index"), \
            patch.object(release, "read_registry", return_value=(0, json.dumps(manifest).encode(), "")) as create:
        assert release.publish([core], targets)[1]
        create.assert_called_once()
        command = create.call_args.args
        assert ref(core, version) in command and set(candidates).issubset(command)
        create.reset_mock()
        source.return_value = {amd: new, arm: other}
        with held_back("inconsistent", core["image"]):
            release.publish([core], targets)
        create.assert_not_called()
        source.return_value = sources
    with TemporaryDirectory() as tmp, patch.dict(os.environ, RUNNER_TEMP=tmp), patch.object(release, "output") as output, \
            patch.object(release, "select_images", return_value=rows), patch.object(release, "git", return_value=b"0"):
        def bake_target():
            return json.loads(Path(tmp, "bake.json").read_text())["target"]["kasm-core-ubuntu-noble"]

        release.prepare(jobs[0])
        assert bake_target()["contexts"]["base"] == f"docker-image://kasmweb/core-test:{version}@{base}"
        assert bake_target()["args"] == {"IMAGE": "kasm-core-ubuntu-noble", "APT_SNAPSHOT": "19700101T000000Z"}
        output.assert_any_call("snapshot", "19700101T000000Z")
        with patch.dict(state, {f"{release.repo(core)}@{parent}": (parent, stable[ref(core, version)][1])}), \
                patch.object(release, "tested_image", return_value=(parent, sizes[amd])):
            release.prepare(dict(jobs[-2], parent_revision=first, pins={"unreleased": "ignored"}))
            feature = json.loads(Path("features/oh-my-zsh/feature.json").read_text())
            assert json.loads(bake_target()["args"]["FEATURE_VERSIONS"]) == {"oh-my-zsh": feature["version"] + " " + feature["sha256"]}
    with patch.dict(state, stable):
        edited = [core, plain, dict(omz, recipe="new")]
        extra = dict(plain, image="kasm-core-test-fish", recipe="fish")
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
        assert jobs[0]["digest"] == new and jobs[2]["parent_revision"] == first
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
            patch.object(release, "git") as external, patch.object(release, "repository_exists", return_value=True):
        release.plan()
        external.assert_not_called()
        output.assert_any_call("promote", "")
        output.assert_any_call("targets", {version: {row["image"]: list(release.ARCHES) for row in rows}})
        output.assert_any_call("absent", [])
        output.assert_any_call("new", [])
    # The nightly check finishes a new image whose first run failed, and Sunday promotes the whole set anyway.
    with patch.dict(os.environ, GITHUB_EVENT_NAME="schedule", MODE="", VERSION=""), \
            patch.object(release, "select_images", return_value=rows), patch.object(release, "plan_channel", return_value=[]), \
            patch.object(release, "new_images", return_value=[omz["image"]]), patch.object(release, "output") as output:
        for cron, new_ones, promote in (("15 19 * * 0-5", [omz["image"]], ""), ("15 19 * * 6", [], "weekly")):
            with patch.dict(os.environ, SCHEDULE=cron):
                release.plan()
            output.assert_any_call("new", new_ones)
            output.assert_any_call("promote", promote)

# A push builds a new image for develop and its first weekly tag, even if no image file changed.
published_images = {key: value for key, value in state.items() if not key.startswith(release.repo(omz) + ":")}
published_images[ref(core, weekly)] = published_images[ref(plain, weekly)] = (index, {})
published_images[ref(core, "develop")], published_images[ref(plain, "develop")] = state[ref(core)], state[ref(plain)]
with patch.dict(os.environ, GITHUB_EVENT_NAME="push", MODE="", VERSION="", PUBLISH="true", GITHUB_SHA=current), \
        patch.dict(state, published_images, clear=True), patch.object(release, "published", side_effect=read), \
        patch.object(release, "upstream", return_value=sources), patch.object(release, "select_images", return_value=rows), \
        patch.object(release, "push_images", return_value=[]), patch.object(release, "resolve_sources"), \
        patch.object(release, "repository_exists", side_effect=lambda name: name != omz["image"]), \
        patch.object(release, "output") as output:
    release.plan()
    output.assert_any_call("targets", {tag: {omz["image"]: list(release.ARCHES)} for tag in ("develop", daily)})
    output.assert_any_call("absent", [omz["image"]])
    output.assert_any_call("new", [omz["image"]])

# An image whose base has a tag of its own gets the same channels on that base, except for the stable version.
own = {"image": "own", "from": "example/desktop:2", "recipe": "own", "features": []}
tools = dict(own, image="own-tools", **{"from": "own"}, recipe="tools")
mixed = [*rows, own, tools]
now = datetime.now(timezone.utc)


def built(row, digests, days=0, tag=daily):
    """Describe a published index whose platforms have the digests of `parents`."""
    created = (now - timedelta(days=days)).isoformat(timespec="seconds")
    return {ref(row, tag): (index, {a: Member(parents[a], {
        **labels(row, digests[a], "current"), release.OCI + "created": created}, sizes[a]) for a in release.ARCHES})}


def lookup(base):
    """Kasm's images are readable, but the base of `own` is gone."""
    if base == own["from"]:
        raise RuntimeError("Cannot inspect")
    return sources


def planned(jobs):
    return [(job["image"], job["arch"], job["digest"]) for job in jobs]


assert [[row["image"] for row in group] for group in release.families(mixed)] == [
    [row["image"] for row in rows], ["own", "own-tools"]]
with patch.dict(state, {**built(own, sources), **built(tools, parents)}), patch.object(release, "published", side_effect=read), \
        patch.object(release, "upstream", return_value=sources) as source:
    assert release.plan_channel(mixed, version, "daily") == []
    source.assert_called_with("example/desktop:2")
    source.reset_mock()
    jobs = release.plan_channel(mixed, version, "develop", {"own"})
    source.assert_called_once_with("example/desktop:2")
    assert planned(jobs) == [(own["image"], a, sources[a]) for a in release.ARCHES] + [(tools["image"], a, "") for a in release.ARCHES]
    # Such a base can stay the same for weeks, so new packages come from a build every week. Kasm's change often enough.
    for days, expected in ((5, 0), (7, 4)):
        with patch.dict(state, built(own, sources, days)):
            assert len(release.plan_channel(mixed, version, "daily")) == expected
    with patch.dict(state, built(core, sources, 30)):
        assert release.plan_channel(mixed, version, "daily") == []
    # A base that cannot be read fails only the builds on it.
    source.side_effect = lookup
    with patch.object(release, "print", create=True) as error:
        assert planned(release.plan_channel(mixed, version, "daily")) == [
            (row["image"], a, "") for row in (own, tools) for a in release.ARCHES]
        assert error.call_args.args[0] == "::error::own: Cannot inspect"
    with TemporaryDirectory() as tmp, patch.dict(os.environ, RUNNER_TEMP=tmp, PUBLISH="true", GITHUB_SHA="current"), \
            patch.object(release, "output"), check.assertRaisesRegex(ValueError, "Invalid registry digest"):
        release.prepare(dict(own, tag=daily, version=version, arch=amd, base=own["from"], digest=""))
    with patch.dict(os.environ, GITHUB_SHA=current):
        for approve in (False, True):
            assert {job["image"] for job in release.plan_channel(mixed, version, "stable", approve=approve)} <= {r["image"] for r in rows}

# An image that fails keeps its tags together with its family. The others are published and promoted.
candidates = {f"{release.repo(row)}@{parents[a]}": (parents[a], {a: Member(parents[a], labels(row, digests[a], "current"))})
              for row, digests in ((core, sources), (plain, parents), (omz, parents), (own, sources), (tools, parents))
              for a in release.ARCHES}
everything = {daily: {row["image"]: list(release.ARCHES) for row in mixed}}
for broken, others in ((own, rows), (tools, rows), (plain, [own, tools])):
    def tested(name, tag, arch):
        if name == broken["image"] and arch == arm:
            raise FileNotFoundError
        return parents[arch], sizes[arch]

    kept = family if broken is plain else "own, own-tools"
    with patch.dict(os.environ, GITHUB_SHA="current"), patch.dict(state, candidates, clear=True), \
            patch.object(release, "published", side_effect=read), patch.object(release, "upstream", return_value=sources), \
            patch.object(release, "tested_image", side_effect=tested), patch.object(release, "push_index"), \
            patch.object(release, "read_registry", return_value=(0, json.dumps(manifest).encode(), "")) as create:
        with held_back("a build or its tests failed", kept):
            assert release.publish(mixed, everything) == ({row["image"] for row in others}, True)
        assert [call.args[3] for call in create.call_args_list] == [ref(row) for row in others]
old = {ref(row, tag): (new, {}) for row in mixed for tag in (weekly, "latest")}
sets = {**built(core, sources), **built(plain, parents), **built(omz, parents), **built(own, sources), **built(tools, parents)}
for missing, others in ((ref(tools), rows), (ref(omz), [own, tools])):
    with patch.dict(state, {**old, **sets, missing: (index, {})}, clear=True), patch.object(release, "published", side_effect=read), \
            patch.object(release, "inspect", side_effect=lambda tag, *args, **kw: read(tag, True)[0]), \
            patch.object(release, "alias") as alias:
        with held_back("Incomplete", family if missing == ref(omz) else "own, own-tools"):
            assert release.promote_weekly(mixed, version)
        assert [call.args[:2] for call in alias.call_args_list] == [
            *((release.repo(row), version + "-previous") for row in others),
            *((release.repo(row), tag) for row in others for tag in (weekly, "latest"))]


def plan(selected=(), **env):
    values = dict(GITHUB_EVENT_NAME="workflow_dispatch", MODE="", VERSION="", IMAGE_NAME="", SCHEDULE="", PUBLISH="true", GITHUB_SHA=current)
    with patch.dict(os.environ, {**values, **env}), patch.object(release, "output") as output, \
            patch.object(release, "select_images", return_value=mixed), \
            patch.object(release, "push_images", return_value=[{"image": name} for name in selected]), \
            patch.object(release, "repository_exists", return_value=True), patch.object(release, "resolve_sources"), \
            patch.object(release, "published", side_effect=read), patch.object(release, "upstream", return_value=sources):
        release.plan()
        return {call.args[0]: call.args[1] for call in output.call_args_list}


# The images had a version of their own until December 2026. The merge that gave them channels publishes the first daily
# and weekly tags too, although the repositories exist.
both = list(release.ARCHES)
known = {ref(row, weekly): (index, {}) for row in rows}
with patch.dict(state, {**known, ref(own, "1.0.0"): (index, {}), ref(own, "latest"): (index, {}), ref(own, "develop"): (index, {})}, clear=True):
    results = plan(["own", "own-tools"], GITHUB_EVENT_NAME="push")
    assert results["new"] == ["own", "own-tools"] and results["absent"] == []
    assert results["targets"] == {tag: {"own": both, "own-tools": both} for tag in ("develop", daily)}
    # Stable never selects them.
    assert results["targets"].keys() == {"develop", daily}
    assert plan(MODE="release", VERSION=version)["targets"] == {version: {row["image"]: both for row in rows}}
    assert plan(["own"], GITHUB_EVENT_NAME="push", PUBLISH="false")["targets"] == {}
    # The branch of an update asks for its own run, which builds the same as a push.
    branch = plan(["own"], PUBLISH="false")
    assert branch == plan(["own"], GITHUB_EVENT_NAME="push", PUBLISH="false") and branch["bases"] and not branch["targets"]
    assert plan(MODE="rebuild", IMAGE_NAME="own")["targets"] == {"develop": {"own": both, "own-tools": both}}
    for mode in ("check", "release"):
        with check.assertRaisesRegex(ValueError, "only applies to rebuild"):
            plan(MODE=mode, IMAGE_NAME="own")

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
    (root / "common").mkdir()
    resolver = shutil.copy("common/resolve_features.py", root / "common")
    (root / "common/settings.json").write_text('{"CODEUP_SHELL": {"default": "bash"}}')
    for name, parent, features in (("kasm-test", {"from": "kasmweb/test"}, "base\n"),
                                   ("kasm-test-sample", {"from": "kasm-test"}, "settings\nexample\ntool\n")):
        folder = root / "images" / name
        folder.mkdir(parents=True)
        (folder / "image.json").write_text(json.dumps({"title": "Test", "description": "Test", **parent}))
        (folder / "features.txt").write_text(features)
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
    args = [sys.executable, "-B", resolver, "kasm-test-sample", "--stage"]

    def stage(name, **changes):
        return subprocess.run([*args, root / name], env=dict(env, **changes), capture_output=True, text=True)

    def installed(name):
        # The build mounts one layer at /features.
        script = (root / name / "features/install.sh").read_text().replace("/features/", f"{root / name}/features/")
        lines = subprocess.check_output(["bash", "-c", script], text=True).splitlines()
        return [line.rstrip() for line in lines if not line.startswith("Installing ")]

    assert stage("inputs").stdout.split() == ["settings", "example", "tool"]
    assert (root / "inputs/apt.conf").read_text() == ""
    tool = "tool 1.2.3 " + checksums[MACHINES[platform.machine()]]
    assert installed("inputs") == [f"example {pin} example/project", tool]
    # Only build inputs reach the layers.
    assert sorted(str(path.relative_to(root / "inputs/features")) for path in (root / "inputs/features").rglob("*")
                  if path.is_file()) == ["example/files/README.md", "example/install.sh", "install.sh",
                                         "tool/files/README.md", "tool/install.sh"]
    # The image gets the settings and session scripts of its parent's features and its own, in order.
    session = root / "inputs/session"
    assert (session / "features.txt").read_text().split() == ["base", "settings", "example", "tool"]
    assert (session / "shells.txt").read_text() == "zsh\n"
    assert list(json.loads((session / "settings.json").read_text())) == ["CODEUP_SHELL", "CODEUP_BASE"]
    assert sorted(path.name for path in (session / "base").iterdir()) == ["session.sh", "start.sh"]
    assert all(os.access(path, os.X_OK) for path in session.glob("*/*.sh"))
    parent_args = [sys.executable, "-B", resolver, "kasm-test", "--stage", root / "parent"]
    # A local build passes the pins of an image to its parent too.
    assert subprocess.check_output(parent_args, env=env, text=True) == "base\n"
    assert (root / "parent/session/features.txt").read_text() == "base\n"
    # A feature without install.sh adds nothing to the build.
    assert (root / "parent/features/install.sh").read_text() == "set -eu\n"
    assert stage("local", FEATURE_VERSIONS="").returncode == 0
    assert installed("local") == [f"example {'c' * 40} {'d' * 64} example/project", tool]
    # A failing installer stops the build.
    (root / "local/features/example/install.sh").write_text("exit 3\n")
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

# A stable build restores its released recipe. The current scripts have loaded their own copy by then.
name = "kasm-core-ubuntu-noble"
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder in ("common", "images", "features", ".github/scripts"):
        shutil.copytree(folder, root / folder)
    git = ["git", "-C", tmp, "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]

    def commit():
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "Fixture"], check=True)
        return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()

    subprocess.run([*git, "init", "-q"], check=True)
    resolver = root / "common/resolve_features.py"
    versions = root / "common/versions.json"
    latest = resolver.read_text()
    # An older resolver can lack what the current scripts need. The build still uses it, with its own bake.py.
    resolver.write_text(latest.replace("def archive_source(", "def archive_source_before("))
    versions.write_text(json.dumps(dict(release.VERSIONS, note="released")))
    released = commit()
    resolver.write_text(latest)
    versions.write_text(json.dumps(release.VERSIONS))
    for added in ("common/added-later.sh", "features/zsh/added-later.sh", "images/kasm-core-ubuntu-noble/added-later.sh"):
        (root / added).touch()
    head = commit()
    # Load the resolver from the fixture, as CI loads it from its own checkout.
    env = dict(os.environ, GITHUB_SHA=head, GITHUB_OUTPUT=str(root / "output"), RUNNER_TEMP=tmp, PUBLISH="false")
    env.pop("GITHUB_STEP_SUMMARY", None)
    row = json.loads(subprocess.check_output([sys.executable, "-B", "-c", (
        "import json, sys; sys.path.insert(0, '.github/scripts'); from release_images import released_recipes; "
        f"print(json.dumps(released_recipes('{released}')['{name}']))")], cwd=tmp, env=env, text=True))
    job = dict(row, tag=version, version=version, arch=amd, revision=released, base="kasmweb/core-ubuntu-noble:" + version, digest=base)
    prepare = [sys.executable, "-B", ".github/scripts/release_images.py", "prepare"]
    subprocess.run(prepare, check=True, cwd=tmp, env=dict(env, JOB=json.dumps(job)), capture_output=True)
    assert "def archive_source_before(" in resolver.read_text() and "note" in versions.read_text()
    assert not list(root.glob("*/added-later.sh")) + list(root.glob("*/*/added-later.sh"))
    assert name in json.loads((root / "bake.json").read_text())["target"]
    # A retry starts from a new checkout. Unknown revisions never reach the build.
    subprocess.run([*git, "reset", "-q", "--hard"], check=True)
    untrusted = subprocess.run(prepare, cwd=tmp, env=dict(env, JOB=json.dumps(dict(job, revision="HEAD~1"))),
                               capture_output=True, text=True)
    assert untrusted.returncode and "Untrusted stable recipe" in untrusted.stderr

# Older releases keep the core in images/core/. The first ones are the recipe labels of the images on Docker Hub.
# Kasm 1.19.0 was released from 57b4854 on 25 Dec 2026. See legacy_images.py.
for released, recipe, features in (
    ("57b4854ac5d34abea914f664739500bbbd10ae2f", "17de0584745ef5b1d52014c1652d333eb97f7b4488147ab8fddbe29d7e23a1aa", False),
    ("29ae6ca4aba341a686bbe0fd52a66ddb3b23afae", "df7353a1f9f304fb5a0098352cea048a5efc346c3295d60671333bd3f239ad9d", True),
    ("7348905db94cc5acf35dd1bdbf6787fc10e8bf71", "42955f506ac4e418e91ac5279219011e09209bf6364aa62e69a52b0222041b06", True),
):
    # The Zsh desktops of these releases had other names, so CI leaves them alone.
    assert {image: row["recipe"] for image, row in release.released_recipes(released).items()} == {name: recipe}
    row = release.released_recipes(released)[name]
    assert (row["title"], row["from"]) == ("Ubuntu Noble Core", "kasmweb/core-ubuntu-noble")
    with TemporaryDirectory() as tmp:
        root = Path(tmp, "checkout")
        git = ["git", "-C", root, "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "clone", "-q", "--shared", ".", root], check=True)
        for folder in ("common", "images", "features", ".github/scripts"):
            shutil.rmtree(root / folder, ignore_errors=True)
            shutil.copytree(folder, root / folder)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "Fixture"], check=True)
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        env = dict(os.environ, GITHUB_SHA=head, GITHUB_OUTPUT=str(root / "output"), RUNNER_TEMP=tmp, PUBLISH="false")
        env.pop("GITHUB_STEP_SUMMARY", None)
        job = dict(row, tag=version, version=version, arch=amd, revision=released,
                   base="kasmweb/core-ubuntu-noble:" + version, digest=base)
        subprocess.run([sys.executable, "-B", ".github/scripts/release_images.py", "prepare"],
                       check=True, cwd=root, env=dict(env, JOB=json.dumps(job)), capture_output=True)
        # The old files are back unchanged, without the current ones.
        assert not (root / "common").exists() and (root / "features").exists() == features
        assert (root / "images/core/ubuntu-noble/test.sh").exists() and (root / "images/common/smoke-test.sh").exists()
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "diff", "--cached", "--quiet", released, "--", "images", "features"], check=True)
        target = json.loads(Path(tmp, "bake.json").read_text())["target"][name]
        assert target["args"]["KASM_TAG"] == f"{version}@{base}"
        assert (root / target["context"] / target["dockerfile"]).is_file()
        assert target["contexts"] == ({"features": "features"} if features else {})
