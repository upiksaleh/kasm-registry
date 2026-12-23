"""Plan CodeUP Kasm builds and promote tested Docker Hub manifests by digest."""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from changed_images import batches, can_promote, git, image_metadata, push_images, select_images, superseded
from resolve_features import feature_source


OCI = "org.opencontainers.image."
RECIPE = "io.codeup.kasm.recipe"
SOURCE = os.environ.get("GITHUB_SERVER_URL", "https://github.com") + "/" + os.environ.get(
    "GITHUB_REPOSITORY", "upiksaleh/kasm-registry")
IMAGETOOLS = ["docker", "buildx", "imagetools"]
VERSIONS = json.loads(Path("images/versions.json").read_text())
DEFAULT = VERSIONS["default"]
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


def upstream(ref):
    manifest = json.loads(inspect(ref, "{{json .Manifest}}"))
    if "manifests" not in manifest:
        value = digest(manifest["digest"])
        if inspect(f"{ref}@{value}", "{{.Image.OS}}/{{.Image.Architecture}}") == "linux/amd64":
            return value
    for entry in manifest.get("manifests", []):
        platform = entry.get("platform", {})
        if platform.get("os") == "linux" and platform.get("architecture") == "amd64":
            return digest(entry["digest"])
    raise ValueError(f"No linux/amd64 manifest for {ref}")


def published(ref):
    # CI pushes single-platform Docker images after testing the loaded image.
    info = inspect(ref, "{{.Manifest.Digest}} {{.Image.OS}}/{{.Image.Architecture}} {{json .Image.Config.Labels}}",
                   optional=True)
    if info is None:
        return None, {}
    value, platform, labels = info.split(" ", 2)
    if platform != "linux/amd64":
        raise ValueError(f"Unexpected platform for {ref}: {platform}")
    return digest(value), json.loads(labels) or {}


def repo(row):
    return "codeupid/kasm-" + row["image"]


def matches(labels, recipe, version, parent):
    return (labels.get(OCI + "source") == SOURCE and labels.get(RECIPE) == recipe
            and labels.get(OCI + "version") == version and labels.get(OCI + "base.digest") == parent)


def plan_channel(rows, version, channel, selected=None, force=False):
    """Resolve core inputs once, then select only missing or changed descendants."""
    tag = "develop" if channel == "develop" else version + "-rolling-daily"
    suffix = "weekly" if channel == "develop" else "daily"
    jobs = []
    for core in rows:
        if core["target"] != "core":
            continue
        children = [r for r in rows if r.get("core") == core["core"] and r["target"] == "workspace"]
        if selected is not None and not any(r["image"] in selected for r in [core, *children]):
            continue
        base = f"kasmweb/{core['image']}:{version}-rolling-{suffix}"
        parent = upstream(base)
        ref = f"{repo(core)}:{tag}"
        current, labels = published(ref)
        rebuild = not matches(labels, core["recipe"], version, parent) or (force and core["image"] in selected)
        if rebuild:
            jobs.append(dict(core, tag=tag, version=version, base=base, digest=parent))
        else:
            summary(f"Reuse `{ref}` at `{current}`")
        for row in children:
            if not rebuild:
                if selected is not None and row["image"] not in selected:
                    continue
                child = f"{repo(row)}:{tag}"
                _, labels = published(child)
                if not force and matches(labels, row["recipe"], version, current):
                    summary(f"Skip `{child}` (unchanged recipe and parent)")
                    continue
            jobs.append(dict(row, tag=tag, version=version, base=ref, digest="" if rebuild else current,
                             core_recipe=core["recipe"], upstream=parent))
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
        jobs.extend(dict(r, tag="develop", version=DEFAULT) for r in direct)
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


def prepare(row):
    title, description = image_metadata(row)
    output("title", title)
    output("description", description)
    pins = row.get("pins", {})
    output("versions", pins)
    output("sources", " ".join(f"{key}@{pin.split()[0]}" for key, pin in pins.items()))
    output("created", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    output("image", f"{repo(row)}:{row['tag']}")
    if "base" not in row:
        return
    base = row["base"]
    parent = row["digest"]
    if row["target"] == "workspace":
        current, labels = published(base)
        if (not current or not matches(labels, row["core_recipe"], row["version"], row["upstream"])
                or (parent and parent != current)
                or (not parent and labels.get(OCI + "revision") != os.environ["GITHUB_SHA"])):
            raise ValueError(f"Expected the verified core for this build: {base}")
        parent = current
    output("digest", parent)
    if row["target"] == "workspace":
        output("context", f"docker-image://docker.io/{base.rsplit(':', 1)[0]}@{parent}")
    else:
        output("kasm_tag", f"{base.rsplit(':', 1)[1]}@{parent}")
    summary(f"Parent for `{row['image']}` is `{base}@{parent}`")


def publish(row):
    if not can_promote(row["image"], "HEAD", "FETCH_HEAD"):
        raise RuntimeError("A newer change superseded this image. Refusing to overwrite the channel.")
    if row["target"] == "core" and upstream(row["base"]) != row["digest"]:
        raise RuntimeError("Upstream changed. Check the current Kasm core before publishing.")
    image = f"{repo(row)}:{row['tag']}"
    subprocess.run(["docker", "push", image], check=True)
    value = digest(inspect(image, "{{.Manifest.Digest}}"))
    summary(f"Published `{image}` at `{value}`")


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
        value, labels = published(ref)
        if not value:
            raise ValueError(f"Missing tested image: {ref}")
        if row["target"] == "core":
            cores[row["core"]] = value
            parent = digest(labels.get(OCI + "base.digest", ""))
        else:
            parent = cores[row["core"]]
        if not matches(labels, row["recipe"], version, parent):
            raise ValueError(f"Missing or inconsistent tested image: {ref}")
        old = inspect(f"{repository}:{target}", "{{.Manifest.Digest}}", optional=True)
        if old != value:
            if old:
                if mode == "release":
                    raise ValueError(f"Stable tag already exists: {repository}:{target}")
                previous.append((repository, version + "-previous", digest(old)))
            else:
                added = True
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
        publish(json.loads(os.environ["JOB"]))
    elif command == "promote":
        rows = select_images()
        newer = superseded("HEAD", "FETCH_HEAD")
        if newer is None or newer:
            raise RuntimeError("Newer image changes must pass verification before promotion")
        versions = [os.environ["VERSION"]] if os.environ.get("VERSION") else SUPPORTED
        added = [promote(rows, v, os.environ["PROMOTE"]) for v in versions]
        output("catalog", any(added))
