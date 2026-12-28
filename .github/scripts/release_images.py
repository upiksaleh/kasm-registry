"""Plan CodeUP Kasm builds and promote tested Docker Hub manifests by digest."""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import legacy_images
from changed_images import INPUTS, VERSIONS as VERSIONS_FILE, batches, can_promote, git, push_images, repository_exists, select_images
from resolve_features import archive_pin, archive_source, has_tag, is_base


OCI = "org.opencontainers.image."
RECIPE = "io.codeup.kasm.recipe"
CHANNEL = "io.codeup.kasm.channel"
SIZE_MB = "io.codeup.kasm.uncompressed-size-mb"
SOURCE = os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/" + os.environ.get(
    "GITHUB_REPOSITORY", "upiksaleh/kasm-registry")
IMAGETOOLS = ["docker", "buildx", "imagetools"]
REGISTRY = "https://registry-1.docker.io"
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


@lru_cache(maxsize=None)
def signed_out():
    return TemporaryDirectory(prefix="docker-")


def not_found(error):
    return error.rstrip().endswith(": not found") or "manifest unknown" in error.lower()


def read_registry(*args):
    """Read without signing in. Docker Hub does not limit that on GitHub's runners, but counts every read of an account."""
    command = [*IMAGETOOLS, *args]
    result = subprocess.run(command, capture_output=True, timeout=90, env=dict(os.environ, DOCKER_CONFIG=signed_out().name))
    if result.returncode and not not_found(result.stderr.decode()):
        # Only the account can read a private repository.
        result = subprocess.run(command, capture_output=True, timeout=90)
    return result.returncode, result.stdout, result.stderr.decode()


def inspect(ref, fmt, optional=False):
    code, content, error = read_registry("inspect", ref, "--format", fmt)
    if code:
        # Only an absent tag is a cache miss. Do not hide auth or network failures.
        if optional and not_found(error):
            return None
        # The registry can also refuse access to a repository that does not exist. Hub tells the two apart.
        if optional and "insufficient_scope" in error and not repository_exists(re.split("[:@]", ref)[0].split("/")[-1]):
            return None
        raise RuntimeError(f"Cannot inspect {ref}: {error.strip()}")
    return content.decode().strip()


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


def families(rows):
    """Group each image on an outside base with the images built on it, base first."""
    return [[row, *(child for child in rows if child["from"] == row["image"])] for row in rows if is_base(row)]


failures = []


@contextmanager
def isolated(family, tag):
    """Let a failed image keep its published tag, together with its family, while all others go on."""
    try:
        yield
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        reason = "a build or its tests failed" if isinstance(error, FileNotFoundError) else error
        names = ", ".join(row["image"] for row in family)
        print(f"::error::{tag} stays as it is for {names}: {reason}")
        failures.append(names)


def matches(labels, recipe, version, parent, revision=None):
    if revision is not None and (labels.get(CHANNEL) != version or labels.get(OCI + "revision") != revision):
        return False
    return (labels.get(OCI + "source") == SOURCE and labels.get(RECIPE) == recipe
            and labels.get(OCI + "version") == version and labels.get(OCI + "base.digest") == parent)


def parent_ref(row, version, tag):
    if has_tag(row):
        return row["from"]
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
    # Kasm has no stable version of a base with a tag of its own.
    rows = [row for family in families(rows) if not has_tag(family[0]) for row in family]
    old = {}
    revisions = {}
    bases = {}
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
        base = name if is_base(row) else row["from"]
        if is_base(row) or base not in bases:
            bases[base] = revisions[name]

    head = os.environ["GITHUB_SHA"]
    result = []
    for row in rows:
        name = row["image"]
        base = name if is_base(row) else row["from"]
        # Recover a missing tag from its released family. New images wait for release.
        if revisions and base not in bases and not approve:
            continue
        revision = revisions.get(name, bases.get(base, head))
        frozen = released_recipes(revision).get(name) if revision != head else row
        if name in revisions:
            if not frozen or any(item.labels.get(RECIPE) != frozen["recipe"] for item in old[name].values()):
                raise ValueError(f"Stable recipe does not match its Git revision: {name}:{version}")
        if approve and (name not in revisions or frozen["recipe"] != row["recipe"]):
            frozen, revision = row, head
        if frozen:
            result.append(dict(frozen, revision=revision))
    return result, old


def outdated(members):
    """Find builds that need new packages, because a base with a tag of its own can stay the same for a long time."""
    limit = datetime.now(timezone.utc) - timedelta(days=6)
    return {arch for arch, item in members.items() if datetime.fromisoformat(item.labels[OCI + "created"]) < limit}


def plan_channel(rows, version, channel, selected=None, force=False, approve=False):
    """Compare the parent and recipe of each platform independently."""
    tag = {"develop": "develop", "daily": version + "-rolling-daily", "stable": version}[channel]
    if tag == version:
        rows, stable = stable_recipes(rows, version, approve)
    jobs = []
    for first, *children in families(rows):
        if selected is not None and not any(r["image"] in selected for r in [first, *children]):
            continue
        base = parent_ref(first, version, tag)
        try:
            parents = upstream(base)
        except (RuntimeError, ValueError) as error:
            # Without a digest, only the builds of this family fail.
            print(f"::error::{first['image']}: {error}")
            parents = dict.fromkeys(ARCHES, "")
        ref = f"{repo(first)}:{tag}"
        existing = stable[first["image"]] if tag == version else published(ref, optional=True)[1]
        old = outdated(existing) if has_tag(first) and channel == "daily" else ()
        rebuild = set()
        for arch in ARCHES:
            current = existing.get(arch)
            if (not current or not matches(current.labels, first["recipe"], version, parents[arch], first.get("revision"))
                    or arch in old or (force and first["image"] in selected)):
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


def plan():
    rows = select_images()
    event = os.environ["GITHUB_EVENT_NAME"]
    mode = os.environ.get("MODE") or "check"
    version = os.environ.get("VERSION")
    if mode not in ("check", "daily", "weekly", "rebuild", "release"):
        raise ValueError("Unknown operation")
    name = os.environ.get("IMAGE_NAME")
    if name and mode != "rebuild":
        raise ValueError("The image input only applies to rebuild")
    if version and version not in SUPPORTED:
        raise ValueError("Unsupported Kasm version")
    versions = [version] if version else SUPPORTED
    promote = ""
    new = []
    jobs = []
    # Another branch only tests what it changes. A workflow's own push starts no run, so it asks for this one.
    pushed = event == "push" or (event == "workflow_dispatch" and mode == "check" and os.environ["PUBLISH"] != "true")
    if pushed or mode == "rebuild":
        if pushed:
            selected = {r["image"] for r in push_images()}
        else:
            selected = {r["image"] for r in rows if not name or r["image"] == name}
            if not selected or (version and version != DEFAULT):
                raise ValueError("Choose a known image and the default Kasm version for develop")
        if os.environ["PUBLISH"] == "true":
            if pushed:
                new = new_images(rows)
            jobs = plan_channel(rows, DEFAULT, "develop", selected | set(new), force=mode == "rebuild")
            if new:
                jobs += plan_channel(rows, DEFAULT, "daily", set(new))
        else:
            jobs = [dict(r, tag="develop", version=DEFAULT, arch=arch)
                    for r in rows if r["image"] in selected for arch in ARCHES]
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

    # Only stable builds have a released revision. They keep its versions of the features.
    resolve_sources([row for row in jobs if "revision" not in row])
    for row in jobs:
        row.pop("features", None)
    targets = {}
    if os.environ.get("PUBLISH") == "true":
        for job in jobs:
            targets.setdefault(job["tag"], {}).setdefault(job["image"], []).append(job["arch"])
    output("targets", targets)
    output("bases", batches([row for row in jobs if is_base(row)]))
    output("children", batches([row for row in jobs if not is_base(row)]))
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
        if is_base(row):
            digest(parent)
        else:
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


def request(url, **options):
    for wait in (2, 10, None):
        try:
            with urlopen(Request(url, **options), timeout=60) as response:
                return response.headers, response.read()
        except URLError as error:
            if wait is None or (isinstance(error, HTTPError) and error.code < 500 and error.code != 429):
                raise RuntimeError(f"{options.get('method', 'GET')} {url.split('?')[0]}: {error}") from error
        time.sleep(wait)


def push_index(repository, tag, content):
    """Give a tag to an index whose platforms are already in the repository. Imagetools would read all of them again."""
    login = base64.b64encode(f"{os.environ['DOCKERHUB_USERNAME']}:{os.environ['DOCKERHUB_TOKEN']}".encode()).decode()
    _, answer = request(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repository}:pull,push",
                        headers={"Authorization": "Basic " + login})
    headers, _ = request(f"{REGISTRY}/v2/{repository}/manifests/{tag}", method="PUT", data=content, headers={
        "Authorization": "Bearer " + json.loads(answer)["token"], "Content-Type": json.loads(content)["mediaType"]})
    value = "sha256:" + hashlib.sha256(content).hexdigest()
    if headers["Docker-Content-Digest"] != value:
        raise RuntimeError(f"Digest mismatch after publishing {repository}:{tag}")
    return value


def join(family, selected, tag, version, stable):
    """Join the tested digests of a family with verified, unchanged platforms."""
    needed = {row["from"] for row in family if row["image"] in selected}
    digests, pending = {}, []
    refresh = False
    for row in family:
        name = row["image"]
        arches = selected.get(name, [])
        if not arches and name not in needed:
            continue
        repository = repo(row)
        ref = f"{repository}:{tag}"
        members = dict(stable[name] if tag == version else published(ref, optional=set(arches) == set(ARCHES))[1])
        previous = catalog_sizes(members)
        for arch in arches:
            value, size = tested_image(name, tag, arch)
            _, part = published(f"{repository}@{value}")
            current = part.get(arch)
            revision = row.get("revision", os.environ["GITHUB_SHA"])
            if not current or current.digest != value or current.labels.get(OCI + "revision") != revision:
                raise ValueError(f"Unexpected build for {ref} on {arch}")
            members[arch] = current._replace(size_mb=size)
        verify(row, members, version, upstream(parent_ref(row, version, tag)) if is_base(row) else digests[row["from"]])
        digests[name] = {arch: item.digest for arch, item in members.items()}
        if arches:
            sizes = catalog_sizes(members)
            for arch in ARCHES:
                if sizes[arch] is None:
                    sizes[arch] = legacy_size(repository, members[arch], arch)
            refresh |= previous != sizes
            pending.append((name, ref, repository, {arch: (members[arch].digest, sizes[arch]) for arch in ARCHES}))
    return pending, refresh


def publish(rows, targets, approve=False):
    """Move a channel only for the families whose builds all passed. Report those images and whether the catalog changes."""
    pending = []
    refresh = False
    for tag, selected in targets.items():
        version = DEFAULT if tag == "develop" else tag.removesuffix("-rolling-daily")
        recipes, stable = stable_recipes(rows, version, approve) if tag == version else (rows, None)
        if set(selected) - {r["image"] for r in recipes}:
            raise ValueError("Recipe selection changed before publication")
        for family in families(recipes):
            if any(row["image"] in selected for row in family):
                with isolated(family, tag):
                    joined, changed = join(family, selected, tag, version, stable)
                    pending += joined
                    refresh |= changed

    for _, ref, repository, values in pending:
        command = ["create", "--dry-run", "-t", ref]
        for arch, (value, size) in values.items():
            command.extend(["--annotation", f"manifest-descriptor[linux/{arch}]:{SIZE_MB}={size}", f"{repository}@{value}"])
        code, content, error = read_registry(*command)
        if code:
            raise RuntimeError(f"Cannot join the platforms of {ref}: {error.strip()}")
        if platforms(json.loads(content)) != values:
            raise RuntimeError(f"Platform digest or size mismatch for {ref}")
        summary(f"Published `{ref}` at `{push_index(repository, ref.rsplit(':', 1)[1], content.strip())}`")
    return {name for name, *_ in pending}, refresh


def alias(repository, tag, value):
    code, content, error = read_registry("inspect", "--raw", f"{repository}@{value}")
    if code:
        raise RuntimeError(f"Cannot read {repository}@{value}: {error.strip()}")
    if "sha256:" + hashlib.sha256(content).hexdigest() != value:
        raise RuntimeError(f"Unexpected content for {repository}@{value}")
    push_index(repository, tag, content)
    summary(f"Promoted `{repository}:{tag}` to `{value}`")


def promotion(family, version, new):
    """List the weekly tags that move to the tested daily images of a family, and those that keep the weeks before."""
    source, target = version + "-rolling-daily", version + "-rolling-weekly"
    parents = None
    previous, updates = [], []
    refresh = False
    wanted = [row for row in family if new is None or row["image"] in new]
    for row in family:
        # The base also proves that a new image on it belongs to the same daily set.
        if not wanted or (row not in wanted and row is not family[0]):
            continue
        repository = repo(row)
        value, members = published(f"{repository}:{source}")
        verify(row, members, version, parents)
        parents = parents or {arch: item.digest for arch, item in members.items()}
        if row not in wanted:
            continue
        old, old_members = published(f"{repository}:{target}", optional=True)
        refresh |= catalog_sizes(old_members) != catalog_sizes(members)
        if old != value:
            if old:
                previous.append((repository, version + "-previous", digest(old)))
            updates.append((repository, target, value))
        if version == DEFAULT and inspect(repository + ":latest", "{{.Manifest.Digest}}", optional=True) != value:
            updates.append((repository, "latest", value))
    return previous, updates, refresh


def promote_weekly(rows, version, new=None):
    """Move the weekly tags to the tested daily set, or give only the new images their first ones."""
    changes = []
    refresh = False
    for family in families(rows):
        with isolated(family, version + "-rolling-weekly"):
            previous, updates, changed = promotion(family, version, new)
            changes.append((previous, updates))
            refresh |= changed
    # Keep every rollback tag before moving any other.
    for group in (*(previous for previous, _ in changes), *(updates for _, updates in changes)):
        for change in group:
            alias(*change)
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
        selected = {name for group in targets.values() for name in group}
        mode = os.environ["PROMOTE"]
        new = json.loads(os.environ["NEW"])
        if not can_promote(None if mode else selected | set(new), "HEAD", "FETCH_HEAD"):
            raise RuntimeError("Newer image changes must pass verification before publication")
        done, refresh = publish(rows, targets, approve=os.environ.get("MODE") == "release")
        if mode == "weekly":
            versions = [os.environ["VERSION"]] if os.environ.get("VERSION") else SUPPORTED
            for version in versions:
                refresh |= promote_weekly(rows, version)
        elif new:
            refresh |= promote_weekly(rows, DEFAULT, new)
        output("catalog", refresh)
        hidden = check_public(sorted(done))
        absent = json.loads(os.environ["ABSENT"])
        output("readmes", [name for name in absent if name in done.difference(hidden) and Path("images", name, "README.md").is_file()])
        if hidden or failures:
            sys.exit(1)
