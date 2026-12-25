"""Plan CodeUP Kasm builds and promote tested Docker Hub manifests by digest."""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, Optional

from changed_images import INPUTS, batches, can_promote, feature_layout, git, image_metadata, push_images, select_images
from resolve_features import archive_source


OCI = "org.opencontainers.image."
RECIPE = "io.codeup.kasm.recipe"
CHANNEL = "io.codeup.kasm.channel"
SIZE_MB = "io.codeup.kasm.uncompressed-size-mb"
SOURCE = os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/" + os.environ.get(
    "GITHUB_REPOSITORY", "upiksaleh/kasm-registry")
IMAGETOOLS = ["docker", "buildx", "imagetools"]
VERSIONS = json.loads(Path("images/versions.json").read_text())
DEFAULT = VERSIONS["default"]
ARCHES = tuple(VERSIONS["architectures"])
if not ARCHES or len(set(ARCHES)) != len(ARCHES) or set(ARCHES) - {"amd64", "arm64"}:
    raise ValueError("Invalid Linux architectures in images/versions.json")
SUPPORTED = VERSIONS["supported"]
if (DEFAULT not in SUPPORTED or len(set(SUPPORTED)) != len(SUPPORTED)
        or not all(re.fullmatch(r"\d+\.\d+\.\d+", v) for v in SUPPORTED)):
    raise ValueError("Invalid Kasm versions in images/versions.json")


def output(key, value):
    if not isinstance(value, str):
        value = json.dumps(value)
    if "\n" in value or "\r" in value:
        raise ValueError(f"Invalid output for {key}")
    with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
        print(f"{key}={value}", file=stream)


def summary(message):
    print(message)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            print("- " + message, file=stream)


def inspect(ref, fmt, optional=False):
    result = subprocess.run([*IMAGETOOLS, "inspect", ref, "--format", fmt],
                            capture_output=True, text=True, timeout=90)
    if result.returncode:
        # Only an absent tag is a cache miss. Do not hide auth or network failures.
        if optional and (result.stderr.rstrip().endswith(": not found") or "manifest unknown" in result.stderr.lower()):
            return None
        raise RuntimeError(f"Cannot inspect {ref}: {result.stderr.strip()}")
    return result.stdout.strip()


def digest(value):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", value):
        raise ValueError(f"Invalid registry digest: {value!r}")
    return value


class Member(NamedTuple):
    digest: str
    labels: dict
    size_mb: Optional[int] = None


def size_mb(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{0,8}", value):
        raise ValueError(f"Invalid uncompressed image size in MB: {value!r}")
    return int(value)


def platforms(manifest):
    values = {}
    for item in manifest["manifests"]:
        platform = item.get("platform", {})
        arch = platform.get("architecture")
        if platform.get("os") != "linux" or arch not in ARCHES:
            continue
        if arch in values:
            raise ValueError(f"Duplicate linux/{arch} manifest")
        size = item.get("annotations", {}).get(SIZE_MB)
        values[arch] = (digest(item["digest"]), size_mb(size) if size is not None else None)
    return values


def upstream(ref):
    manifest = json.loads(inspect(ref, "{{json .Manifest}}"))
    values = platforms(manifest) if "manifests" in manifest else {}
    for arch in ARCHES:
        if arch not in values:
            raise ValueError(f"No linux/{arch} manifest for {ref}")
    return {arch: value for arch, (value, _) in values.items()}


def published(ref, optional=False):
    """Read an index and its platform labels together, including legacy single-image tags."""
    info = inspect(ref, "[{{json .Manifest}},{{json .Image}}]", optional=optional)
    if info is None:
        return None, {}
    manifest, configs = json.loads(info)
    value = digest(manifest["digest"])
    if "manifests" in manifest:
        members = platforms(manifest)
    else:
        arch = configs["architecture"]
        members = {arch: (value, None)}
        configs = {f"linux/{arch}": configs}
    result = {}
    for arch, (member, size) in members.items():
        config = configs.get(f"linux/{arch}", {})
        if arch not in ARCHES or config.get("os") != "linux" or config.get("architecture") != arch:
            raise ValueError(f"Unexpected platform for {ref}: {arch}")
        result[arch] = Member(member, config["config"].get("Labels") or {}, size)
    return value, result


def repo(row):
    return "codeupid/kasm-" + row["image"]


def matches(labels, recipe, version, parent, revision=None):
    if revision is not None and (labels.get(CHANNEL) != version or labels.get(OCI + "revision") != revision):
        return False
    return (labels.get(OCI + "source") == SOURCE and labels.get(RECIPE) == recipe
            and labels.get(OCI + "version") == version and labels.get(OCI + "base.digest") == parent)


def parent_ref(core, version, tag):
    if tag == "develop":
        tag = version + "-rolling-weekly"
    return f"kasmweb/core-{core}:{tag}"


def check_revision(revision):
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or git("merge-base", revision, "HEAD").decode().strip() != revision):
        raise ValueError(f"Untrusted stable recipe revision: {revision!r}")


@lru_cache(maxsize=None)
def released_recipes(revision):
    """Read only recipe files from the default branch's history. Keep CI code current."""
    check_revision(revision)
    with TemporaryDirectory() as folder:
        # Revisions from before the features/ folder existed only have images/.
        paths = git("ls-tree", "--name-only", revision, *(path.rstrip("/") for path in INPUTS)).decode().split()
        subprocess.run(["tar", "-x", "-C", folder], input=git("archive", revision, *paths), check=True)
        rows = select_images(revision=revision, root=Path(folder))
    return {row["image"]: row for row in rows}


def stable_recipes(rows, version, approve):
    """Keep each released recipe until an explicit release accepts edits on the default branch."""
    rows = [row for row in rows if row["target"] != "standalone"]
    old = {}
    revisions = {}
    families = {}
    for row in rows:
        name = row["image"]
        index, members = published(f"{repo(row)}:{version}", optional=True)
        old[name] = members
        if index is None:
            continue
        if not members:
            raise ValueError(f"No recognized stable platforms: {name}:{version}")
        labels = [item.labels for item in members.values()]
        if any(label.get(OCI + "source") != SOURCE or label.get(OCI + "version") != version for label in labels):
            raise ValueError(f"Unexpected stable image owner or version: {name}:{version}")
        if any(label.get(CHANNEL) != version for label in labels):
            if approve:
                continue
            raise ValueError(f"Use release to migrate the legacy stable tag {name}:{version}")
        refs = {label.get(OCI + "revision", "") for label in labels}
        if len(refs) != 1:
            raise ValueError(f"Inconsistent stable revisions: {name}:{version}")
        revisions[name] = refs.pop()
        if row["target"] == "core" or row["core"] not in families:
            families[row["core"]] = revisions[name]

    head = os.environ["GITHUB_SHA"]
    result = []
    for row in rows:
        name = row["image"]
        # Recover a missing tag from its released family. New variants wait for release.
        if revisions and row["core"] not in families and not approve:
            continue
        revision = revisions.get(name, families.get(row["core"], head))
        frozen = released_recipes(revision).get(name) if revision != head else row
        if name in revisions:
            if not frozen or any(item.labels.get(RECIPE) != frozen["recipe"] for item in old[name].values()):
                raise ValueError(f"Stable recipe does not match its Git revision: {name}:{version}")
        if approve and (name not in revisions or frozen["recipe"] != row["recipe"]):
            frozen, revision = row, head
        if frozen:
            result.append(dict(frozen, revision=revision))
    return result, old


def plan_channel(rows, version, channel, selected=None, force=False, approve=False):
    """Compare the parent and recipe of each platform independently."""
    tag = {"develop": "develop", "daily": version + "-rolling-daily", "stable": version}[channel]
    if tag == version:
        rows, stable = stable_recipes(rows, version, approve)
    jobs = []
    for core in rows:
        if core["target"] != "core":
            continue
        children = [r for r in rows if r.get("core") == core["core"] and r["target"] == "workspace"]
        if selected is not None and not any(r["image"] in selected for r in [core, *children]):
            continue
        base = parent_ref(core["core"], version, tag)
        parents = upstream(base)
        ref = f"{repo(core)}:{tag}"
        existing = stable[core["image"]] if tag == version else published(ref, optional=True)[1]
        rebuild = set()
        for arch in ARCHES:
            current = existing.get(arch)
            if (not current or not matches(current.labels, core["recipe"], version, parents[arch], core.get("revision"))
                    or (force and core["image"] in selected)):
                rebuild.add(arch)
                jobs.append(dict(core, tag=tag, arch=arch, version=version, base=base, digest=parents[arch]))
            else:
                summary(f"Reuse `{ref}` on {arch} at `{current.digest}`")
        for row in children:
            chosen = selected is None or row["image"] in selected
            if not chosen and not rebuild:
                continue
            child = f"{repo(row)}:{tag}"
            variants = stable[row["image"]] if tag == version else published(child, optional=True)[1]
            for arch in ARCHES:
                parent = "" if arch in rebuild else existing[arch].digest
                current = variants.get(arch)
                if (parent and current and not (force and chosen)
                        and matches(current.labels, row["recipe"], version, parent, row.get("revision"))):
                    summary(f"Skip `{child}` on {arch} (unchanged recipe and parent)")
                    continue
                job = dict(row, tag=tag, arch=arch, version=version, base=ref, digest=parent,
                           core_recipe=core["recipe"], upstream=parents[arch])
                if tag == version:
                    job["core_revision"] = core["revision"]
                jobs.append(job)
    return jobs


def plan():
    rows = select_images()
    event = os.environ["GITHUB_EVENT_NAME"]
    mode = os.environ.get("MODE") or "check"
    version = os.environ.get("VERSION")
    if mode not in ("check", "daily", "weekly", "rebuild", "release"):
        raise ValueError("Unknown operation")
    if os.environ.get("IMAGE_NAME") and mode != "rebuild":
        raise ValueError("The image input only applies to rebuild")
    if version and version not in SUPPORTED:
        raise ValueError("Unsupported Kasm version")
    versions = [version] if version else SUPPORTED
    promote = ""
    jobs = []
    if event == "push" or mode == "rebuild":
        if event == "push":
            selected = {r["image"] for r in push_images()}
        else:
            name = os.environ.get("IMAGE_NAME")
            selected = {r["image"] for r in rows if not name or r["image"] == name}
            if not selected or (version and version != DEFAULT):
                raise ValueError("Choose a known image and the default Kasm version for develop")
        direct = [r for r in rows if r["image"] in selected]
        if os.environ["PUBLISH"] == "true":
            jobs = plan_channel(rows, DEFAULT, "develop", selected, force=mode == "rebuild")
            direct = [r for r in direct if r["target"] == "standalone"]
        jobs.extend(dict(r, tag="develop", version=DEFAULT, arch=arch) for r in direct for arch in ARCHES)
    elif mode == "release":
        if not version:
            raise ValueError("Specify the exact Kasm version for a stable release")
        jobs = plan_channel(rows, version, "stable", approve=True)
    else:
        if mode == "check" and DEFAULT in versions:
            jobs.extend(plan_channel(rows, DEFAULT, "develop"))
        for v in versions:
            jobs.extend(plan_channel(rows, v, "daily"))
            if mode == "check":
                jobs.extend(plan_channel(rows, v, "stable"))
        if mode == "weekly" or os.environ.get("SCHEDULE") == "15 19 * * 6":
            promote = "weekly"

    cores = [row for row in jobs if row["target"] == "core"]
    children = [row for row in jobs if row["target"] != "core"]
    resolve_sources([row for row in children if row["tag"] != row["version"]])
    for row in children:
        row.pop("features", None)
    targets = {}
    if os.environ.get("PUBLISH") == "true":
        for job in jobs:
            targets.setdefault(job["tag"], {}).setdefault(job["image"], []).append(job["arch"])
    output("targets", targets)
    output("cores", batches(cores))
    output("children", batches(children))
    output("promote", promote)
    summary(f"Selected {len(jobs)} build(s).")


def resolve_sources(jobs):
    pins = {}
    for row in jobs:
        for name in row.get("features", []):
            source = archive_source(Path("."), name)
            if source is None:
                continue
            if source not in pins:
                repo_name, ref = source
                revision = git("ls-remote", "--exit-code", f"https://github.com/{repo_name}.git",
                               f"refs/heads/{ref}").decode().split()[0]
                if not re.fullmatch("[0-9a-f]{40}", revision):
                    raise ValueError(f"Invalid revision for {repo_name}")
                archive = subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--max-time", "120",
                                                   f"https://codeload.github.com/{repo_name}/tar.gz/{revision}"])
                pins[source] = f"{revision} {hashlib.sha256(archive).hexdigest()}"
                summary(f"GitHub archive `{repo_name}@{ref}` pinned to `{pins[source]}`")
            row.setdefault("pins", {})[name] = pins[source]


def tested_image(image, tag, arch):
    path = Path(os.environ["RUNNER_TEMP"]) / "tested" / f"{tag}-{arch}-{image}"
    value, size = path.read_text().split()
    return digest(value), size_mb(size)


def prepare(row):
    if row.get("revision", os.environ["GITHUB_SHA"]) != os.environ["GITHUB_SHA"]:
        # The current resolver and versions are already loaded. An older copy may not suit these scripts.
        check_revision(row["revision"])
        # Folders that the released revision lacks are removed, so its own layout is the only one left.
        git("restore", "--source=" + row["revision"], "--worktree", "--", *INPUTS)
    title, description = image_metadata(row)
    output("title", title)
    output("description", description)
    pins = row.get("pins", {})
    if row["tag"] == row["version"]:
        pins = {}
        revision = row["revision"]
        stamp = int(git("show", "-s", "--format=%ct", revision))
        output("snapshot", datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        # Read the pins from the restored Git tree, never a moving upstream branch.
        recipe = next(r for r in select_images(revision=revision) if r["image"] == row["image"])
        if recipe["recipe"] != row["recipe"]:
            raise ValueError("Stable build inputs changed")
        root = Path(".")
        for name in recipe.get("features", []):
            pin = feature_layout(root).archive_pin(root, name)
            if pin is not None:
                if not re.fullmatch(r"[0-9a-f]{40} [0-9a-f]{64}", pin):
                    raise ValueError(f"Invalid release pin for {name}")
                pins[name] = pin
        summary(f"Stable recipe for `{row['image']}:{row['tag']}` at `{revision}`")
    output("versions", pins)
    output("sources", " ".join(f"{key}@{pin.split()[0]}" for key, pin in pins.items()))
    output("created", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    # On the default branch Bake exports by digest without assigning a public tag.
    output("image", repo(row) if os.environ["PUBLISH"] == "true" else f"{repo(row)}:{row['tag']}")
    if "base" not in row:
        return
    base = row["base"]
    parent = row["digest"]
    if row["target"] == "workspace":
        arch = row["arch"]
        staged = not parent
        if staged:
            parent, _ = tested_image("core-" + row["core"], row["tag"], arch)
        _, members = published(f"{base.rsplit(':', 1)[0]}@{parent}")
        current = members.get(arch)
        if (not current or current.digest != parent
                or not matches(current.labels, row["core_recipe"], row["version"], row["upstream"], row.get("core_revision"))
                or (staged and not row.get("core_revision") and current.labels.get(OCI + "revision") != os.environ["GITHUB_SHA"])):
            raise ValueError(f"Expected the verified {arch} core for this build: {base}")
    output("digest", parent)
    if row["target"] == "workspace":
        output("context", f"docker-image://docker.io/{base.rsplit(':', 1)[0]}@{parent}")
    else:
        output("kasm_tag", f"{base.rsplit(':', 1)[1]}@{parent}")
    summary(f"Parent for `{row['image']}` is `{base}@{parent}`")


def verify(row, members, version, parents):
    if set(members) != set(ARCHES):
        raise ValueError(f"Incomplete platform set for {row['image']}")
    for arch, member in members.items():
        labels = member.labels
        parent = parents[arch] if parents else digest(labels.get(OCI + "base.digest", ""))
        if not matches(labels, row["recipe"], version, parent, row.get("revision")):
            raise ValueError(f"Missing or inconsistent tested image: {row['image']} ({arch})")


def catalog_sizes(members):
    return {arch: member.size_mb for arch, member in members.items()}


def legacy_size(repository, member, arch):
    # A reused platform from before size tracking needs one measurement by immutable digest.
    ref = f"{repository}@{member.digest}"
    subprocess.run(["docker", "pull", "--platform", f"linux/{arch}", ref], check=True)
    return size_mb(subprocess.check_output(["node", "processing/get_image_sizes.js", ref], text=True).strip())


def publish(rows, targets, approve=False):
    """Join tested digests with verified, unchanged platforms before moving any channel."""
    pending = []
    refresh = False
    for tag, selected in targets.items():
        version = DEFAULT if tag == "develop" else tag.removesuffix("-rolling-daily")
        recipes = rows
        if tag == version:
            recipes, stable = stable_recipes(rows, version, approve)
            if set(selected) - {r["image"] for r in recipes}:
                raise ValueError("Stable recipe selection changed before publication")
        needed = {r["core"] for r in recipes if r["image"] in selected and r["target"] == "workspace"}
        cores = {}
        for row in sorted(recipes, key=lambda r: r["target"]):
            name = row["image"]
            arches = selected.get(name, [])
            if not arches and not (row["target"] == "core" and row["core"] in needed):
                continue
            repository = repo(row)
            ref = f"{repository}:{tag}"
            members = {}
            full_build = set(arches) == set(ARCHES)
            managed = row["target"] != "standalone"
            if tag == version:
                members.update(stable[name])
            elif not full_build or (managed and not refresh):
                # Full rebuilds only need the old index to detect new catalog choices.
                _, current = published(ref, optional=full_build)
                members.update(current)
            previous = catalog_sizes(members)
            for arch in arches:
                value, size = tested_image(name, tag, arch)
                _, part = published(f"{repository}@{value}")
                current = part.get(arch)
                revision = row.get("revision", os.environ["GITHUB_SHA"])
                if not current or current.digest != value or current.labels.get(OCI + "revision") != revision:
                    raise ValueError(f"Unexpected build for {ref} on {arch}")
                members[arch] = current._replace(size_mb=size)
            if row["target"] == "core":
                parents = upstream(parent_ref(row["core"], version, tag))
                cores[row["core"]] = {arch: item.digest for arch, item in members.items()}
            elif row["target"] == "workspace":
                parents = cores[row["core"]]
            else:
                parents = dict.fromkeys(ARCHES, "")
            verify(row, members, version, parents)
            if arches:
                sizes = catalog_sizes(members)
                for arch in ARCHES:
                    if sizes[arch] is None:
                        sizes[arch] = legacy_size(repository, members[arch], arch)
                refresh |= managed and previous != sizes
                pending.append((ref, repository, {arch: (members[arch].digest, sizes[arch]) for arch in ARCHES}))

    for ref, repository, values in pending:
        command = [*IMAGETOOLS, "create", "-t", ref]
        for arch, (value, size) in values.items():
            command.extend(["--annotation", f"manifest-descriptor[linux/{arch}]:{SIZE_MB}={size}", f"{repository}@{value}"])
        subprocess.run(command, check=True)
        manifest = json.loads(inspect(ref, "{{json .Manifest}}"))
        if platforms(manifest) != values:
            raise RuntimeError(f"Platform digest or size mismatch after publishing {ref}")
        summary(f"Published `{ref}` at `{digest(manifest['digest'])}`")
    return refresh


def alias(repository, tag, value):
    ref = f"{repository}:{tag}"
    subprocess.run([*IMAGETOOLS, "create", "--prefer-index=false", "-t", ref,
                    f"{repository}@{value}"], check=True)
    if inspect(ref, "{{.Manifest.Digest}}") != value:
        raise RuntimeError(f"Digest mismatch after promoting {ref}")
    summary(f"Promoted `{ref}` to `{value}`")


def promote_weekly(rows, version):
    source, target = version + "-rolling-daily", version + "-rolling-weekly"
    cores = {}
    previous, updates = [], []
    refresh = False
    # Validate the entire set before moving any public release tag.
    for row in sorted(rows, key=lambda r: r["target"]):
        if row["target"] == "standalone":
            continue
        repository = repo(row)
        ref = f"{repository}:{source}"
        value, members = published(ref)
        verify(row, members, version, None if row["target"] == "core" else cores[row["core"]])
        if row["target"] == "core":
            cores[row["core"]] = {arch: item.digest for arch, item in members.items()}
        old, old_members = published(f"{repository}:{target}", optional=True)
        refresh |= catalog_sizes(old_members) != catalog_sizes(members)
        if old != value:
            if old:
                previous.append((repository, version + "-previous", digest(old)))
            updates.append((repository, target, value))
        if version == DEFAULT:
            if inspect(repository + ":latest", "{{.Manifest.Digest}}", optional=True) != value:
                updates.append((repository, "latest", value))
    for change in previous + updates:
        alias(*change)
    if not updates:
        summary(f"Skip `{target}` (all digests already current)")
    return refresh


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "plan":
        plan()
    elif command == "prepare":
        prepare(json.loads(os.environ["JOB"]))
    elif command == "publish":
        rows = select_images()
        targets = json.loads(os.environ["TARGETS"])
        selected = {name for group in targets.values() for name in group}
        mode = os.environ["PROMOTE"]
        if not can_promote(None if mode else selected, "HEAD", "FETCH_HEAD"):
            raise RuntimeError("Newer image changes must pass verification before publication")
        refresh = publish(rows, targets, approve=os.environ.get("MODE") == "release")
        if mode == "weekly":
            versions = [os.environ["VERSION"]] if os.environ.get("VERSION") else SUPPORTED
            for version in versions:
                refresh |= promote_weekly(rows, version)
        output("catalog", refresh)
