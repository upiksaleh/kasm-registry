"""Plan CodeUP Kasm builds and promote tested Docker Hub manifests by digest."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, Optional

import legacy_images
from changed_images import INPUTS, VERSIONS as VERSIONS_FILE, batches, can_promote, git, push_images, repository_exists, select_images
from resolve_features import KASM, archive_pin, archive_source


OCI = "org.opencontainers.image."
RECIPE = "io.codeup.kasm.recipe"
CHANNEL = "io.codeup.kasm.channel"
SIZE_MB = "io.codeup.kasm.uncompressed-size-mb"
SOURCE = os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/" + os.environ.get(
    "GITHUB_REPOSITORY", "upiksaleh/kasm-registry")
IMAGETOOLS = ["docker", "buildx", "imagetools"]
VERSIONS = json.loads(Path(VERSIONS_FILE).read_text())
DEFAULT = VERSIONS["default"]
ARCHES = tuple(VERSIONS["architectures"])
if not ARCHES or len(set(ARCHES)) != len(ARCHES) or set(ARCHES) - {"amd64", "arm64"}:
    raise ValueError(f"Invalid Linux architectures in {VERSIONS_FILE}")
SUPPORTED = VERSIONS["supported"]
if (DEFAULT not in SUPPORTED or len(set(SUPPORTED)) != len(SUPPORTED)
        or not all(re.fullmatch(r"\d+\.\d+\.\d+", v) for v in SUPPORTED)):
    raise ValueError(f"Invalid Kasm versions in {VERSIONS_FILE}")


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
        # The registry can also refuse access to a repository that does not exist. Hub tells the two apart.
        if optional and "insufficient_scope" in result.stderr and not repository_exists(re.split("[:@]", ref)[0].split("/")[-1]):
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
    return "codeupid/" + row["image"]


def is_custom(row):
    """Tell the images with their own version and schedule from those that follow Kasm."""
    return "update" in row


def on_kasm(row):
    """Tell the images built on Kasm's from those built on another image of ours."""
    return row["from"].startswith(KASM) and not is_custom(row)


def parents_first(rows):
    return sorted(rows, key=lambda row: not on_kasm(row))


def matches(labels, recipe, version, parent, revision=None):
    if revision is not None and (labels.get(CHANNEL) != version or labels.get(OCI + "revision") != revision):
        return False
    return (labels.get(OCI + "source") == SOURCE and labels.get(RECIPE) == recipe
            and labels.get(OCI + "version") == version and labels.get(OCI + "base.digest") == parent)


def parent_ref(row, version, tag):
    if tag == "develop":
        tag = version + "-rolling-weekly"
    return f"{row['from']}:{tag}"


def check_revision(revision):
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or git("merge-base", revision, "HEAD").decode().strip() != revision):
        raise ValueError(f"Untrusted stable recipe revision: {revision!r}")


@lru_cache(maxsize=None)
def released_recipes(revision):
    """Read only recipe files from the default branch's history. Keep CI code current."""
    check_revision(revision)
    with TemporaryDirectory() as folder:
        # Older revisions do not have all of these folders.
        paths = git("ls-tree", "--name-only", revision, *(path.rstrip("/") for path in INPUTS)).decode().split()
        subprocess.run(["tar", "-x", "-C", folder], input=git("archive", revision, *paths), check=True)
        rows = select_images(revision=revision, root=Path(folder))
    return {row["image"]: row for row in rows}


def stable_recipes(rows, version, approve):
    """Keep each released recipe until an explicit release accepts edits on the default branch."""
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
        family = name if on_kasm(row) else row["from"]
        if on_kasm(row) or family not in families:
            families[family] = revisions[name]

    head = os.environ["GITHUB_SHA"]
    result = []
    for row in rows:
        name = row["image"]
        family = name if on_kasm(row) else row["from"]
        # Recover a missing tag from its released family. New images wait for release.
        if revisions and family not in families and not approve:
            continue
        revision = revisions.get(name, families.get(family, head))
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
    for first in rows:
        if not on_kasm(first):
            continue
        children = [r for r in rows if r["from"] == first["image"]]
        if selected is not None and not any(r["image"] in selected for r in [first, *children]):
            continue
        base = parent_ref(first, version, tag)
        parents = upstream(base)
        ref = f"{repo(first)}:{tag}"
        existing = stable[first["image"]] if tag == version else published(ref, optional=True)[1]
        rebuild = set()
        for arch in ARCHES:
            current = existing.get(arch)
            if (not current or not matches(current.labels, first["recipe"], version, parents[arch], first.get("revision"))
                    or (force and first["image"] in selected)):
                rebuild.add(arch)
                jobs.append(dict(first, tag=tag, arch=arch, version=version, base=base, digest=parents[arch]))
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
                           parent_recipe=first["recipe"], upstream=parents[arch])
                if tag == version:
                    job["parent_revision"] = first["revision"]
                jobs.append(job)
    return jobs


def new_images(rows):
    """Find the images without a weekly tag. Their first tested daily build gets it, so the catalog has them at once."""
    tag = DEFAULT + "-rolling-weekly"
    return sorted(row["image"] for row in rows if published(f"{repo(row)}:{tag}", optional=True)[0] is None)


def is_published(row):
    """Tell whether the version of a custom image is on Docker Hub for every platform."""
    return set(published(f"{repo(row)}:{row['version']}", optional=True)[1]) == set(ARCHES)


def due(row, now):
    """Decide whether the version tag of a custom image needs a new build. A failed one is due again the next night."""
    if row["update"] == "manual":
        return False
    _, members = published(f"{repo(row)}:{row['version']}", optional=True)
    if set(members) != set(ARCHES):
        return True
    # Weekly images are rebuilt on Sunday and monthly ones on the first day, in the time zone of the schedule.
    start = now.astimezone(timezone(timedelta(hours=8))).replace(hour=0, minute=0, second=0, microsecond=0)
    start -= timedelta(days=(start.weekday() + 1) % 7 if row["update"] == "weekly" else start.day - 1)
    return any(datetime.fromisoformat(item.labels[OCI + "created"]) < start for item in members.values())


def plan_custom(rows, tag):
    """Build both platforms of custom images on the current digest of their base."""
    jobs = []
    for row in rows:
        try:
            parents = upstream(row["from"])
        except (RuntimeError, ValueError) as error:
            # Let the build of this image fail and all others go on.
            print(f"::error::{row['image']}: {error}")
            parents = dict.fromkeys(ARCHES, "")
        jobs.extend(dict(row, tag=tag or row["version"], arch=arch, base=row["from"], digest=parents[arch]) for arch in ARCHES)
    return jobs


def plan():
    rows = select_images()
    event = os.environ["GITHUB_EVENT_NAME"]
    mode = os.environ.get("MODE") or "check"
    version = os.environ.get("VERSION")
    if mode not in ("check", "daily", "weekly", "rebuild", "release"):
        raise ValueError("Unknown operation")
    name = os.environ.get("IMAGE_NAME")
    custom = [row for row in rows if is_custom(row)]
    rows = [row for row in rows if not is_custom(row)]
    release = [row for row in custom if mode == "release" and row["image"] == name]
    if name and mode != "rebuild" and not release:
        raise ValueError("The image input only applies to rebuild, and to release for a custom image")
    if version and version not in SUPPORTED:
        raise ValueError("Unsupported Kasm version")
    versions = [version] if version else SUPPORTED
    promote = ""
    new = []
    jobs = []
    if event == "push" or mode == "rebuild":
        if event == "push":
            selected = {r["image"] for r in push_images()}
        else:
            selected = {r["image"] for r in rows + custom if not name or r["image"] == name}
            if not selected or (version and version != DEFAULT):
                raise ValueError("Choose a known image and the default Kasm version for develop")
        if os.environ["PUBLISH"] == "true":
            if event == "push":
                new = new_images(rows)
            jobs = plan_channel(rows, DEFAULT, "develop", selected | set(new), force=mode == "rebuild")
            if new:
                jobs += plan_channel(rows, DEFAULT, "daily", set(new))
            changed = [row for row in custom if row["image"] in selected]
            jobs += plan_custom(changed, "develop")
            if event == "push":
                # The catalog offers a custom image by its version, so a new version does not wait for the night.
                jobs += plan_custom([row for row in changed if row["update"] != "manual" and not is_published(row)], None)
        else:
            jobs = [dict(r, tag="develop", version=r.get("version", DEFAULT), arch=arch)
                    for r in rows + custom if r["image"] in selected for arch in ARCHES]
    elif release:
        if version:
            raise ValueError("A custom image has its own version. Leave the Kasm version empty")
        jobs = plan_custom(release, None)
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
        elif DEFAULT in versions:
            # Pick up new images whose first run failed.
            new = new_images(rows)
        if mode == "check" and not version:
            now = datetime.now(timezone.utc)
            jobs.extend(plan_custom([row for row in custom if due(row, now)], None))

    # Only stable builds have a released revision. They keep its versions of the features.
    resolve_sources([row for row in jobs if "revision" not in row])
    for row in jobs:
        row.pop("features", None)
    targets, custom_targets = {}, {}
    if os.environ.get("PUBLISH") == "true":
        for job in jobs:
            group = custom_targets if is_custom(job) else targets
            group.setdefault(job["tag"], {}).setdefault(job["image"], []).append(job["arch"])
    output("targets", targets)
    output("custom_targets", custom_targets)
    output("bases", batches([row for row in jobs if on_kasm(row)]))
    output("children", batches([row for row in jobs if not on_kasm(row) and not is_custom(row)]))
    output("custom", batches([row for row in jobs if is_custom(row)]))
    output("promote", promote)
    output("new", new)
    # The push below creates these repositories, with the default visibility of the organization.
    built = sorted({job["image"] for job in jobs}) if os.environ.get("PUBLISH") == "true" else []
    output("absent", [name for name in built if not repository_exists(name)])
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
    pins = row.get("pins", {})
    snapshot = ""
    if "revision" in row:
        pins = {}
        revision = row["revision"]
        stamp = int(git("show", "-s", "--format=%ct", revision))
        snapshot = datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        # Read the pins from the restored Git tree, never a moving upstream branch.
        recipe = next(r for r in select_images(revision=revision) if r["image"] == row["image"])
        if recipe["recipe"] != row["recipe"]:
            raise ValueError("Stable build inputs changed")
        for name in recipe["features"]:
            pin = archive_pin(Path("."), name)
            if pin is not None:
                if not re.fullmatch(r"[0-9a-f]{40} [0-9a-f]{64}", pin):
                    raise ValueError(f"Invalid release pin for {name}")
                pins[name] = pin
        summary(f"Stable recipe for `{row['image']}:{row['tag']}` at `{revision}`")
    output("snapshot", snapshot)
    output("sources", " ".join(f"{key}@{pin.split()[0]}" for key, pin in pins.items()))
    output("created", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    # On the default branch Bake exports by digest without assigning a public tag.
    output("image", repo(row) if os.environ["PUBLISH"] == "true" else f"{repo(row)}:{row['tag']}")
    base = ""
    if "base" in row:
        base, parent = row["base"], row["digest"]
        if is_custom(row):
            digest(parent)
        elif not on_kasm(row):
            arch = row["arch"]
            staged = not parent
            if staged:
                parent, _ = tested_image(row["from"], row["tag"], arch)
            _, members = published(f"{base.rsplit(':', 1)[0]}@{parent}")
            current = members.get(arch)
            if (not current or current.digest != parent
                    or not matches(current.labels, row["parent_recipe"], row["version"], row["upstream"], row.get("parent_revision"))
                    or (staged and not row.get("parent_revision") and current.labels.get(OCI + "revision") != os.environ["GITHUB_SHA"])):
                raise ValueError(f"Expected the verified {arch} parent for this build: {base}")
        output("digest", parent)
        summary(f"Parent for `{row['image']}` is `{base}@{parent}`")
        base = f"{base}@{parent}"
    write_bake_file(row, base, pins, snapshot)


def write_bake_file(row, base, pins, snapshot):
    """Describe the build with the files of the checked-out revision."""
    file = Path(os.environ["RUNNER_TEMP"], "bake.json")
    if "legacy" in row:
        file.write_text(json.dumps(legacy_images.bake_file(Path("."), row, base, snapshot)))
    else:
        env = dict(os.environ, KASM_TAG=row["version"], APT_SNAPSHOT=snapshot, FEATURE_VERSIONS=json.dumps(pins) if pins else "")
        command = [sys.executable, "-B", "common/bake.py", *(["--base", f"docker-image://{base}"] if base else [])]
        file.write_text(subprocess.check_output(command, env=env, text=True))
    output("bake", str(file))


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
        needed = {r["from"] for r in recipes if r["image"] in selected}
        digests = {}
        for row in parents_first(recipes):
            name = row["image"]
            arches = selected.get(name, [])
            if not arches and name not in needed:
                continue
            repository = repo(row)
            ref = f"{repository}:{tag}"
            members = {}
            full_build = set(arches) == set(ARCHES)
            if tag == version:
                members.update(stable[name])
            elif not full_build or not refresh:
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
            parents = upstream(parent_ref(row, version, tag)) if on_kasm(row) else digests[row["from"]]
            digests[name] = {arch: item.digest for arch, item in members.items()}
            verify(row, members, version, parents)
            if arches:
                sizes = catalog_sizes(members)
                for arch in ARCHES:
                    if sizes[arch] is None:
                        sizes[arch] = legacy_size(repository, members[arch], arch)
                refresh |= previous != sizes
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


def publish_custom(rows, targets):
    """Publish each custom image that passed its tests. One that failed keeps its tags and does not hold up the others."""
    done = set()
    refresh = False
    for tag, selected in targets.items():
        for row in rows:
            if row["image"] not in selected:
                continue
            repository, command, values = repo(row), [], {}
            try:
                tested = {arch: tested_image(row["image"], tag, arch) for arch in ARCHES}
            except FileNotFoundError:
                print(f"::error::{row['image']}:{tag} did not pass its build and tests. The published image stays.")
                continue
            for arch, (value, size) in tested.items():
                _, part = published(f"{repository}@{value}")
                current = part.get(arch)
                if (not current or current.digest != value or current.labels.get(OCI + "revision") != os.environ["GITHUB_SHA"]
                        or current.labels.get(RECIPE) != row["recipe"]):
                    raise ValueError(f"Unexpected build for {repository}:{tag} on {arch}")
                values[arch] = (value, size)
                command += ["--annotation", f"manifest-descriptor[linux/{arch}]:{SIZE_MB}={size}", f"{repository}@{value}"]
            if tag != "develop":
                previous = catalog_sizes(published(f"{repository}:{tag}", optional=True)[1])
                refresh |= previous != {arch: size for arch, (_, size) in values.items()}
            # latest follows the released version, never develop.
            names = [tag] if tag == "develop" else [tag, "latest"]
            subprocess.run([*IMAGETOOLS, "create", *(part for name in names for part in ("-t", f"{repository}:{name}")), *command],
                           check=True)
            for name in names:
                if platforms(json.loads(inspect(f"{repository}:{name}", "{{json .Manifest}}"))) != values:
                    raise RuntimeError(f"Platform digest or size mismatch after publishing {repository}:{name}")
                summary(f"Published `{repository}:{name}`")
            done.add(row["image"])
    return done, refresh


def alias(repository, tag, value):
    ref = f"{repository}:{tag}"
    subprocess.run([*IMAGETOOLS, "create", "--prefer-index=false", "-t", ref,
                    f"{repository}@{value}"], check=True)
    if inspect(ref, "{{.Manifest.Digest}}") != value:
        raise RuntimeError(f"Digest mismatch after promoting {ref}")
    summary(f"Promoted `{ref}` to `{value}`")


def promote_weekly(rows, version, new=None):
    """Move the weekly tags to the tested daily set, or give only the new images their first ones."""
    source, target = version + "-rolling-daily", version + "-rolling-weekly"
    digests = {}
    previous, updates = [], []
    refresh = False
    # Validate the entire set before moving any public release tag.
    needed = {row["from"] for row in rows if new is not None and row["image"] in new}
    for row in parents_first(rows):
        wanted = new is None or row["image"] in new
        if not wanted and row["image"] not in needed:
            continue
        repository = repo(row)
        ref = f"{repository}:{source}"
        value, members = published(ref)
        verify(row, members, version, None if on_kasm(row) else digests[row["from"]])
        digests[row["image"]] = {arch: item.digest for arch, item in members.items()}
        if not wanted:
            continue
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


def check_public(names, waits=(5, 15, 30)):
    """Report the published images that nobody else can pull. Docker Hub lists a new repository after a moment."""
    hidden = [name for name in names if not repository_exists(name)]
    for wait in waits:
        if not hidden:
            break
        time.sleep(wait)
        hidden = [name for name in hidden if not repository_exists(name)]
    for name in hidden:
        print(f"::error::codeupid/{name} was published, but it is private. Make it public in its settings on Docker Hub, "
              "and let new repositories be public by default.")
    return hidden


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "plan":
        plan()
    elif command == "prepare":
        prepare(json.loads(os.environ["JOB"]))
    elif command == "publish":
        rows = select_images()
        targets = json.loads(os.environ["TARGETS"])
        custom_targets = json.loads(os.environ["CUSTOM_TARGETS"])
        custom = [row for row in rows if is_custom(row)]
        rows = [row for row in rows if not is_custom(row)]
        selected = {name for group in [*targets.values(), *custom_targets.values()] for name in group}
        mode = os.environ["PROMOTE"]
        new = json.loads(os.environ["NEW"])
        if not can_promote(None if mode else selected | set(new), "HEAD", "FETCH_HEAD"):
            raise RuntimeError("Newer image changes must pass verification before publication")
        refresh = publish(rows, targets, approve=os.environ.get("MODE") == "release")
        if mode == "weekly":
            versions = [os.environ["VERSION"]] if os.environ.get("VERSION") else SUPPORTED
            for version in versions:
                refresh |= promote_weekly(rows, version)
        elif new:
            refresh |= promote_weekly(rows, DEFAULT, new)
        output("catalog", refresh)
        done, refresh = publish_custom(custom, custom_targets)
        if refresh:
            output("catalog", refresh)
        done |= {name for group in targets.values() for name in group}
        hidden = check_public(sorted(done))
        absent = json.loads(os.environ["ABSENT"])
        output("readmes", [name for name in absent if name in done.difference(hidden) and Path("images", name, "README.md").is_file()])
        if hidden:
            sys.exit(1)
