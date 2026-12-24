"""Plan CodeUP Kasm builds and promote tested Docker Hub manifests by digest."""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from changed_images import batches, can_promote, git, image_metadata, push_images, select_images
from resolve_features import feature_source


OCI = "org.opencontainers.image."
RECIPE = "io.codeup.kasm.recipe"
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


def platforms(manifest):
    values = {}
    for item in manifest["manifests"]:
        platform = item.get("platform", {})
        arch = platform.get("architecture")
        if platform.get("os") != "linux" or arch not in ARCHES:
            continue
        if arch in values:
            raise ValueError(f"Duplicate linux/{arch} manifest")
        values[arch] = digest(item["digest"])
    return values


def upstream(ref):
    manifest = json.loads(inspect(ref, "{{json .Manifest}}"))
    values = platforms(manifest) if "manifests" in manifest else {}
    for arch in ARCHES:
        if arch not in values:
            raise ValueError(f"No linux/{arch} manifest for {ref}")
    return values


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
        members = {arch: value}
        configs = {f"linux/{arch}": configs}
    result = {}
    for arch, member in members.items():
        config = configs.get(f"linux/{arch}", {})
        if arch not in ARCHES or config.get("os") != "linux" or config.get("architecture") != arch:
            raise ValueError(f"Unexpected platform for {ref}: {arch}")
        result[arch] = (member, config["config"].get("Labels") or {})
    return value, result


def repo(row):
    return "codeupid/kasm-" + row["image"]


def matches(labels, recipe, version, parent):
    return (labels.get(OCI + "source") == SOURCE and labels.get(RECIPE) == recipe
            and labels.get(OCI + "version") == version and labels.get(OCI + "base.digest") == parent)


def parent_ref(core, version, tag):
    suffix = "weekly" if tag == "develop" else "daily"
    return f"kasmweb/core-{core}:{version}-rolling-{suffix}"


def plan_channel(rows, version, channel, selected=None, force=False):
    """Compare the parent and recipe of each platform independently."""
    tag = "develop" if channel == "develop" else version + "-rolling-daily"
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
        _, existing = published(ref, optional=True)
        rebuild = set()
        for arch in ARCHES:
            current, labels = existing.get(arch, (None, {}))
            if not matches(labels, core["recipe"], version, parents[arch]) or (force and core["image"] in selected):
                rebuild.add(arch)
                jobs.append(dict(core, tag=tag, arch=arch, version=version, base=base, digest=parents[arch]))
            else:
                summary(f"Reuse `{ref}` on {arch} at `{current}`")
        for row in children:
            chosen = selected is None or row["image"] in selected
            if not chosen and not rebuild:
                continue
            child = f"{repo(row)}:{tag}"
            _, variants = published(child, optional=True)
            for arch in ARCHES:
                parent = "" if arch in rebuild else existing[arch][0]
                _, labels = variants.get(arch, (None, {}))
                if parent and not (force and chosen) and matches(labels, row["recipe"], version, parent):
                    summary(f"Skip `{child}` on {arch} (unchanged recipe and parent)")
                    continue
                jobs.append(dict(row, tag=tag, arch=arch, version=version, base=ref, digest=parent,
                                 core_recipe=core["recipe"], upstream=parents[arch]))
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
        promote = "release"
    else:
        if mode == "check" and DEFAULT in versions:
            jobs.extend(plan_channel(rows, DEFAULT, "develop"))
        for v in versions:
            jobs.extend(plan_channel(rows, v, "daily"))
        if mode == "weekly" or os.environ.get("SCHEDULE") == "15 19 * * 6":
            promote = "weekly"

    cores = [row for row in jobs if row["target"] == "core"]
    children = [row for row in jobs if row["target"] != "core"]
    resolve_sources(children)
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
            source = feature_source(Path("images/features") / name)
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


def tested_digest(image, tag, arch):
    path = Path(os.environ["RUNNER_TEMP"]) / "tested" / f"{tag}-{arch}-{image}"
    return digest(path.read_text().strip())


def prepare(row):
    title, description = image_metadata(row)
    output("title", title)
    output("description", description)
    pins = row.get("pins", {})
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
            parent = tested_digest("core-" + row["core"], row["tag"], arch)
        _, members = published(f"{base.rsplit(':', 1)[0]}@{parent}")
        current, labels = members.get(arch, (None, {}))
        if (current != parent or not matches(labels, row["core_recipe"], row["version"], row["upstream"])
                or (staged and labels.get(OCI + "revision") != os.environ["GITHUB_SHA"])):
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
    for arch, (_, labels) in members.items():
        parent = parents[arch] if parents else digest(labels.get(OCI + "base.digest", ""))
        if not matches(labels, row["recipe"], version, parent):
            raise ValueError(f"Missing or inconsistent tested image: {row['image']} ({arch})")


def publish(rows, targets):
    """Join tested digests with verified, unchanged platforms before moving any channel."""
    pending = []
    for tag, selected in targets.items():
        version = DEFAULT if tag == "develop" else tag.removesuffix("-rolling-daily")
        needed = {r["core"] for r in rows if r["image"] in selected and r["target"] == "workspace"}
        cores = {}
        for row in sorted(rows, key=lambda r: r["target"]):
            name = row["image"]
            arches = selected.get(name, [])
            if not arches and not (row["target"] == "core" and row["core"] in needed):
                continue
            repository = repo(row)
            ref = f"{repository}:{tag}"
            members = {}
            if set(arches) != set(ARCHES):
                _, current = published(ref)
                members.update(current)
            for arch in arches:
                value = tested_digest(name, tag, arch)
                _, part = published(f"{repository}@{value}")
                actual, labels = part.get(arch, (None, {}))
                if actual != value or labels.get(OCI + "revision") != os.environ["GITHUB_SHA"]:
                    raise ValueError(f"Unexpected build for {ref} on {arch}")
                members[arch] = part[arch]
            if row["target"] == "core":
                parents = upstream(parent_ref(row["core"], version, tag))
                cores[row["core"]] = {arch: val for arch, (val, _) in members.items()}
            elif row["target"] == "workspace":
                parents = cores[row["core"]]
            else:
                parents = dict.fromkeys(ARCHES, "")
            verify(row, members, version, parents)
            if arches:
                pending.append((ref, repository, {arch: members[arch][0] for arch in ARCHES}))

    for ref, repository, values in pending:
        subprocess.run([*IMAGETOOLS, "create", "-t", ref,
                        *(f"{repository}@{value}" for value in values.values())], check=True)
        manifest = json.loads(inspect(ref, "{{json .Manifest}}"))
        if platforms(manifest) != values:
            raise RuntimeError(f"Platform digest mismatch after publishing {ref}")
        summary(f"Published `{ref}` at `{digest(manifest['digest'])}`")


def alias(repository, tag, value):
    ref = f"{repository}:{tag}"
    subprocess.run([*IMAGETOOLS, "create", "--prefer-index=false", "-t", ref,
                    f"{repository}@{value}"], check=True)
    if inspect(ref, "{{.Manifest.Digest}}") != value:
        raise RuntimeError(f"Digest mismatch after promoting {ref}")
    summary(f"Promoted `{ref}` to `{value}`")


def promote(rows, version, mode):
    weekly = version + "-rolling-weekly"
    source, target = (weekly, version) if mode == "release" else (version + "-rolling-daily", weekly)
    cores = {}
    previous, updates = [], []
    added = False
    # Validate the entire set before moving any public release tag.
    for row in sorted(rows, key=lambda r: r["target"]):
        if row["target"] == "standalone":
            continue
        repository = repo(row)
        ref = f"{repository}:{source}"
        value, members = published(ref)
        verify(row, members, version, None if row["target"] == "core" else cores[row["core"]])
        if row["target"] == "core":
            cores[row["core"]] = {arch: val for arch, (val, _) in members.items()}
        old, old_members = published(f"{repository}:{target}", optional=True)
        if set(old_members) != set(members):
            added = True
        if old != value:
            if old:
                if mode == "release":
                    raise ValueError(f"Stable tag already exists: {repository}:{target}")
                previous.append((repository, version + "-previous", digest(old)))
            updates.append((repository, target, value))
        if mode == "weekly" and version == DEFAULT:
            if inspect(repository + ":latest", "{{.Manifest.Digest}}", optional=True) != value:
                updates.append((repository, "latest", value))
    for change in previous + updates:
        alias(*change)
    if not updates:
        summary(f"Skip `{target}` (all digests already current)")
    return added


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
        publish(rows, targets)
        if mode:
            versions = [os.environ["VERSION"]] if os.environ.get("VERSION") else SUPPORTED
            added = [promote(rows, v, mode) for v in versions]
            output("catalog", any(added))
