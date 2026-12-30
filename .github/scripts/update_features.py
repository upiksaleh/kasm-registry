"""Find new versions of the tools in features/ and write them with their checksums to the working tree.

features/README.md describes the "releases" field that this follows. With --check, nothing changes. It proves that the
field of each tool leads to the version and checksums that are checked in.
"""

import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import re
import sys
import time
import zipfile
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from pathlib import Path
from typing import NamedTuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
from resolve_features import FOLDER, load_feature


# Makers withdraw most broken releases within a few days.
MINIMUM_AGE = timedelta(days=3)
ARCHES = ("amd64", "arm64")
NUMBERS = r"\d+(?:\.\d+)+"
# Packages in an install.sh that belong to the release of the distribution, such as "docker-ce=5:$FEATURE_VERSION-1~$release".
PINS = re.compile(rf"([a-z0-9][a-z0-9.+-]*)=((?:\d+:)?)(\$FEATURE_VERSION|{NUMBERS})-1~\$release")


class Update(NamedTuple):
    label: str
    old: str
    new: str
    link: str = ""


class Missing(RuntimeError):
    """The server has no such file."""


def request(url, method="GET"):
    headers = {"User-Agent": "kasm-registry"}
    if url.startswith("https://api.github.com/") and os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    for wait in (2, 10, None):
        try:
            return urlopen(Request(url, headers=headers, method=method), timeout=60)
        except (URLError, TimeoutError) as error:
            if wait is None or (isinstance(error, HTTPError) and error.code < 500 and error.code != 429):
                missing = isinstance(error, HTTPError) and error.code == 404
                raise (Missing if missing else RuntimeError)(f"Cannot read {url}: {error}") from error
        time.sleep(wait)


def read(url):
    # GitHub sometimes closes the connection in the middle of a long answer.
    for wait in (2, 10, None):
        try:
            with request(url) as response:
                return response.read()
        except (HTTPException, OSError) as error:
            if wait is None:
                raise RuntimeError(f"Cannot read all of {url}: {error}") from error
        time.sleep(wait)


def newest_releases(repository, current):
    """List the newest 100 releases, but only as far as the current one. Some projects have 27 MB of them."""
    for page in range(1, 5):
        releases = json.loads(read(f"https://api.github.com/repos/{repository}/releases?per_page=25&page={page}"))
        yield from releases
        if len(releases) < 25 or any(
                re.fullmatch(rf"[A-Za-z-]*{re.escape(current)}", release["tag_name"]) for release in releases):
            return


def digests(url, *algorithms):
    values = [hashlib.new(algorithm) for algorithm in algorithms]
    with request(url) as response:
        while chunk := response.read(1 << 20):
            for value in values:
                value.update(chunk)
    return [value.digest() for value in values]


def sha256(url):
    return digests(url, "sha256")[0].hex()


def number(version):
    return tuple(int(part) for part in version.split("."))


def find_releases(repository, current, limit, check=False, major=None):
    """List newer versions on GitHub that are no preview and old enough, highest first, or the current one to check it.

    With major, only versions that start with that number count.
    """
    found = {}
    for release in newest_releases(repository, current):
        # Tags look like v1.2.3, 1.2.3 or rust-v1.2.3. Anything after the numbers marks a preview.
        tag = re.fullmatch(rf"[A-Za-z-]*({NUMBERS})", release["tag_name"])
        if tag and not release["draft"] and not release["prerelease"] and major in (None, tag[1].split(".")[0]):
            if check or datetime.fromisoformat(release["published_at"].replace("Z", "+00:00")) <= limit:
                found.setdefault(tag[1], release)
    if check:
        if current not in found:
            raise ValueError(f"{repository} has no release {current} among its newest 100")
        return [(current, found[current])]
    if not found:
        raise ValueError(f"No release of {repository} is old enough")
    return [(version, found[version]) for version in sorted(found, key=number, reverse=True) if number(version) > number(current)]


def published_checksum(text, file):
    """Read a checksum file, which lists one download per line or holds only the checksum of this one."""
    values = set()
    for line in text.splitlines():
        words = line.split()
        if len(words) == 2 and words[1].lstrip("*").removeprefix("./") == file:
            values.add(words[0].lower())
    if not values and len(text.split()) == 1:
        values.add(text.strip().lower())
    if len(values) != 1 or not re.fullmatch(r"[0-9a-f]{64}", value := values.pop()):
        raise ValueError(f"No checksum for {file}")
    return value


def release_checksum(rule, version, release, arch):
    """Return the checksum that the maker publishes for a download, after comparing it with the download."""
    download = rule["download"][arch] if isinstance(rule["download"], dict) else rule["download"]
    names = {"version": version, "arch": arch}
    url = download.format(**names)
    file = url.rsplit("/", 1)[1]
    if "checksum" in rule:
        expected = published_checksum(read(rule["checksum"].format(download=url, **names)).decode(), file)
    else:
        listed = [asset.get("digest") or "" for asset in release["assets"] if asset["browser_download_url"] == url]
        if len(listed) != 1 or not re.fullmatch(r"sha256:[0-9a-f]{64}", listed[0]):
            raise ValueError(f"GitHub has no checksum for {file}")
        expected = listed[0].removeprefix("sha256:")
    actual = sha256(url)
    if actual != expected:
        raise ValueError(f"The published checksum of {file} is {expected}, but the download has {actual}")
    return actual


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected {old} once")
    return text.replace(old, new)


def update_release(folder, feature, limit, check):
    rule, old = feature["releases"], feature["version"]
    unknown = rule.keys() - {"repository", "download", "checksum", "major"}
    if unknown:
        raise ValueError(f"Unknown field {', '.join(sorted(unknown))} in releases")
    single = isinstance(feature["sha256"], str)
    pinned = {"": feature["sha256"]} if single else feature["sha256"]
    for version, release in find_releases(rule["repository"], old, limit, check, rule.get("major")):
        try:
            checksums = {arch: release_checksum(rule, version, release, arch) for arch in pinned}
            break
        except Missing as error:
            # Some releases are only for other systems. The one before may still be newer than ours.
            if check:
                raise
            print(f"::warning::{folder.name}: skipped {version}. {error}")
    else:
        return [], {}
    if check:
        if checksums != pinned:
            raise ValueError(f"The checksums of {version} differ from feature.json")
        return [], {}
    link = f"https://github.com/{rule['repository']}/releases/tag/{release['tag_name']}"
    return [Update(feature["name"], old, version, link)], write_version(folder, feature, version, checksums)


def write_version(folder, feature, version, checksums):
    file = folder / "feature.json"
    text = replace(file.read_text(), f'"version": "{feature["version"]}"', f'"version": "{version}"')
    pinned = feature["sha256"]
    for arch, value in ({"": pinned} if isinstance(pinned, str) else pinned).items():
        text = replace(text, value, checksums[arch])
    return {file: text}


def update_npm(folder, feature, limit, check):
    """Follow programs on npm, which publishes a SHA-512 of each package. The SHA-256 comes from the same download."""
    specs, old = feature["releases"]["npm"], feature["version"]
    if set(specs) != set(feature["sha256"]):
        raise ValueError("npm needs one package for each checksum")
    packages = {}
    for arch, spec in specs.items():
        name, _, form = spec.rpartition("@")
        packages[arch] = json.loads(read(f"https://registry.npmjs.org/{name.replace('/', '%2f')}")), form

    def ready(version):
        """Tell whether every architecture has this version, for long enough and without a warning from its maker."""
        for package, form in packages.values():
            full, latest = form.format(version=version), package["dist-tags"].get("latest", "")
            if full not in package["versions"] or package["versions"][full].get("deprecated"):
                return False
            # Makers try higher versions under other names, such as next, before they become the latest.
            if re.fullmatch(NUMBERS, latest) and number(version) > number(latest):
                return False
            if datetime.fromisoformat(package["time"][full].replace("Z", "+00:00")) > limit:
                return False
        return True

    if check:
        version = old
    else:
        package, form = next(iter(packages.values()))
        pattern = re.escape(form).replace(re.escape("{version}"), f"({NUMBERS})")
        known = [match[1] for full in package["versions"] if (match := re.fullmatch(pattern, full))]
        version = max((item for item in known if number(item) > number(old) and ready(item)), key=number, default=None)
        if version is None:
            return [], {}
    checksums = {}
    for arch, (package, form) in packages.items():
        dist = package["versions"][form.format(version=version)]["dist"]
        published, value = digests(dist["tarball"], "sha512", "sha256")
        if dist["integrity"] != "sha512-" + base64.b64encode(published).decode():
            raise ValueError(f"The checksum on npm does not match {dist['tarball']}")
        checksums[arch] = value.hex()
    if check:
        if checksums != feature["sha256"]:
            raise ValueError(f"The checksums of {version} differ from feature.json")
        return [], {}
    name, _, full = next(iter(specs.values())).rpartition("@")
    link = f"https://www.npmjs.com/package/{name}/v/{full.format(version=version)}"
    return [Update(feature["name"], old, version, link)], write_version(folder, feature, version, checksums)


def update_go(folder, feature, limit, check):
    """Follow Go, whose toolchains are also modules. Its checksum database has a hash of the files in each one."""
    platforms, old = feature["releases"]["go"], feature["version"]
    if set(platforms) != set(feature["sha256"]):
        raise ValueError("go needs one platform for each checksum")
    module = "golang.org/toolchain"
    proxy = f"https://proxy.golang.org/{module}/@v/"

    def published(version):
        info = json.loads(read(f"{proxy}v0.0.1-go{version}.{next(iter(platforms.values()))}.info"))
        return datetime.fromisoformat(info["Time"].replace("Z", "+00:00"))

    if check:
        version = old
    else:
        # Previews such as 1.28rc1 do not match.
        listed = read(proxy + "list").decode().split()
        known = [set(re.findall(rf"^v0\.0\.1-go({NUMBERS})\.{re.escape(item)}$", "\n".join(listed), re.M)) for item in platforms.values()]
        newer = sorted((item for item in set.intersection(*known) if number(item) > number(old)), key=number, reverse=True)
        version = next((item for item in newer if published(item) <= limit), None)
        if version is None:
            return [], {}
    checksums = {}
    for arch, item in platforms.items():
        full = f"v0.0.1-go{version}.{item}"
        data = read(f"{proxy}{full}.zip")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            files = "".join(f"{hashlib.sha256(archive.read(name)).hexdigest()}  {name}\n" for name in sorted(archive.namelist()))
        expected = "h1:" + base64.b64encode(hashlib.sha256(files.encode()).digest()).decode()
        if f"{module} {full} {expected}" not in read(f"https://sum.golang.org/lookup/{module}@{full}").decode().splitlines():
            raise ValueError(f"The checksum database of Go does not match {full}")
        checksums[arch] = hashlib.sha256(data).hexdigest()
    if check:
        if checksums != feature["sha256"]:
            raise ValueError(f"The checksums of {version} differ from feature.json")
        return [], {}
    return ([Update(feature["name"], old, version, f"https://go.dev/doc/devel/release#go{version}")],
            write_version(folder, feature, version, checksums))


def update_branch(folder, feature, limit, check):
    """Follow a branch of a project without releases. GitHub publishes no checksum for it, but the commit fixes the content."""
    source, old = feature["source"], feature["version"]
    archive = f"https://codeload.github.com/{source['repository']}/tar.gz/"
    if check:
        if sha256(archive + old) != feature["sha256"]:
            raise ValueError(f"The checksum of {old} differs from feature.json")
        return [], {}
    api = f"https://api.github.com/repos/{source['repository']}"
    new = json.loads(read(f"{api}/commits?sha={source['ref']}&until={limit:%Y-%m-%dT%H:%M:%SZ}&per_page=1"))[0]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", new):
        raise ValueError(f"Invalid commit {new!r}")
    # Someone may have pinned a newer commit by hand.
    if new == old or json.loads(read(f"{api}/compare/{old}...{new}?per_page=1"))["status"] != "ahead":
        return [], {}
    text = replace((folder / "feature.json").read_text(), old, new)
    text = replace(text, feature["sha256"], sha256(archive + new))
    link = f"https://github.com/{source['repository']}/compare/{old[:10]}...{new[:10]}"
    return [Update(feature["name"], old[:10], new[:10], link)], {folder / "feature.json": text}


def update_packages(folder, feature, limit, check):
    """Follow the packages of a maker's own APT repository. APT checks them with the key that sha256 belongs to."""
    rule = feature["releases"]
    if sha256(f"{rule['apt']}/gpg") != feature["sha256"]:
        raise ValueError("The signing key changed. Compare it with the maker's announcement before you accept it")
    script = (folder / "install.sh").read_text()
    pins = {}
    for package, epoch, version in PINS.findall(script):
        pins.setdefault("" if version.startswith("$") else package, []).append((package, epoch, version))
    if "" not in pins:
        raise ValueError("install.sh has no package with $FEATURE_VERSION")
    indexes = []
    for arch in ARCHES:
        index = gzip.decompress(read(f"{rule['apt']}/dists/{rule['suite']}/stable/binary-{arch}/Packages.gz")).decode()
        stanzas = (dict(re.findall(r"^(Package|Version|Filename): (.+)$", stanza, re.M)) for stanza in index.split("\n\n"))
        indexes.append({(item["Package"], item["Version"]): item["Filename"] for item in stanzas if item})

    def files(packages, version):
        """Return the package files of a version, or nothing if one of them does not exist."""
        paths = [[path for (name, full), path in index.items() if name == package
                  and re.fullmatch(rf"{re.escape(epoch + version)}-1~\w+\.[\d.]+~{re.escape(rule['suite'])}", full)]
                 for index in indexes for package, epoch, _ in packages]
        return [path[0] for path in paths] if all(paths) else []

    def old_enough(path):
        with request(f"{rule['apt']}/{path}", "HEAD") as response:
            return parsedate_to_datetime(response.headers["Last-Modified"]) <= limit

    updates = []
    text = (folder / "feature.json").read_text()
    for name, packages in pins.items():
        old = packages[0][2] if name else feature["version"]
        if check:
            if not files(packages, old):
                raise ValueError(f"{name or feature['name']} {old} is not in the repository")
            continue
        known = {version[1] for package, full in indexes[0] if package == packages[0][0]
                 and (version := re.match(rf"(?:\d+:)?({NUMBERS})-1~", full))}
        for new in sorted((version for version in known if number(version) > number(old)), key=number, reverse=True):
            paths = files(packages, new)
            if paths and all(old_enough(path) for path in paths):
                if name:
                    script = replace(script, f"{name}={packages[0][1]}{old}-1~", f"{name}={packages[0][1]}{new}-1~")
                else:
                    text = replace(text, f'"version": "{old}"', f'"version": "{new}"')
                updates.append(Update(name or feature["name"], old, new))
                break
    return updates, {folder / "feature.json": text, folder / "install.sh": script} if updates else {}


def update_features(root, limit, check=False, only=()):
    """Update every feature on its own, so that one with a problem does not hold up the others."""
    updates, failed, manual = [], {}, []
    for path in sorted((root / FOLDER).glob("*/feature.json")):
        name = path.parent.name
        if only and name not in only:
            continue
        try:
            feature = load_feature(root, name)
            if "source" in feature:
                follow = update_branch
            elif "releases" in feature:
                follow = next((rule for field, rule in (("apt", update_packages), ("npm", update_npm), ("go", update_go))
                               if field in feature["releases"]), update_release)
            else:
                if "version" in feature:
                    manual.append(name)
                continue
            found, files = follow(path.parent, feature, limit, check)
            for file, text in files.items():
                file.write_text(text)
            updates += found
            print(f"{name}: " + (", ".join(f"{item.label} {item.old} -> {item.new}" for item in found)
                                 or ("matches the maker's release" if check else "up to date")))
        except (KeyError, IndexError, HTTPException, OSError, RuntimeError, ValueError) as error:
            failed[name] = f"{type(error).__name__} {error}" if isinstance(error, (KeyError, IndexError)) else str(error)
            print(f"::error::{name}: {failed[name]}")
    if manual:
        print(f"::warning::Without releases in feature.json, so updated by hand: {', '.join(manual)}")
    return updates, failed


def describe(updates, failed):
    """Write the title and text of the pull request."""
    names = [item.label for item in updates]
    title = "chore(features): update " + (
        f"{len(names)} tools" if len(names) > 4 else " and ".join(filter(None, [", ".join(names[:-1]), names[-1]])))
    rows = []
    for label, old, new, link in updates:
        major = re.fullmatch(NUMBERS, old) and number(new)[0] > number(old)[0]
        rows.append(f"| {label} | {old} | {f'[{new}]({link})' if link else new}{' (new major version)' if major else ''} |")
    lines = ["| Tool | From | To |", "| --- | --- | --- |", *rows, "",
             f"Each version has been out for at least {MINIMUM_AGE.days} days. Every download matches the checksum that its maker, "
             "GitHub, npm or the Go project publishes. APT checks the packages of Docker. Oh My Zsh has no releases, so it is pinned to a commit.", "",
             "Merging rebuilds the images. The next run replaces this branch, so do not add commits to it."]
    if failed:
        lines += ["", "Not updated because of a problem:", "", *(f"- `{name}`: {reason}" for name, reason in failed.items())]
    return title, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("features", nargs="*", help="only these, instead of all")
    parser.add_argument("--check", action="store_true", help="compare the checked-in versions and change nothing")
    parser.add_argument("--body", type=Path, help="write the text of the pull request to this file")
    args = parser.parse_args()
    updates, failed = update_features(Path("."), datetime.now(timezone.utc) - MINIMUM_AGE, args.check, args.features)
    title = ""
    if updates:
        title, body = describe(updates, failed)
        if args.body:
            args.body.write_text(body)
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            print(f"title={title}", file=stream)
    # The workflow opens the pull request for the others before it reports the failure.
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
