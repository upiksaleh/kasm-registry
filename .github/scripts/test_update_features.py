"""Exercise the update rules with made-up releases and no network."""

import base64
import gzip
import hashlib
import io
import json
import shutil
import zipfile
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import update_features as updater
from resolve_features import load_feature


check = TestCase()
now = datetime(2026, 12, 24, tzinfo=timezone.utc)
limit = now - updater.MINIMUM_AGE
pages, dates = {}, {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Response(io.BytesIO):
    headers = {}


def request(url, method="GET"):
    if url not in pages:
        raise updater.Missing(f"Cannot read {url}")
    response = Response(pages[url])
    response.headers = {"Last-Modified": format_datetime(dates.get(url, now - timedelta(days=9)), usegmt=True)}
    return response


def release(tag, days=9, files=(), **fields):
    return {"tag_name": tag, "draft": False, "prerelease": False, "assets": [
        {"browser_download_url": url, "digest": "sha256:" + digest(pages[url])} for url in files],
        "published_at": f"{now - timedelta(days=days):%Y-%m-%dT%H:%M:%SZ}", **fields}


def write(root, name, script="true\n", **fields):
    folder = root / "features" / name
    folder.mkdir(parents=True)
    (folder / "feature.json").write_text(json.dumps(
        {"name": name.title(), "description": "Test", "category": "tool", **fields}, indent=2) + "\n")
    (folder / "install.sh").write_text(script)


def run(root, **options):
    with redirect_stdout(io.StringIO()) as log:
        updates, failed = updater.update_features(root, limit, **options)
    return updates, failed, log.getvalue()


# Every rule in the repository has known fields and placeholders, and a download for each checksum.
for path in Path("features").glob("*/feature.json"):
    feature = load_feature(Path("."), path.parent.name)
    rule = feature.get("releases")
    if rule is None:
        continue
    if "apt" in rule:
        assert set(rule) == {"apt", "suite"}, path
        continue
    if "npm" in rule:
        assert set(rule) == {"npm"} and set(rule["npm"]) == set(feature["sha256"]), path
        assert all("@" in spec[1:] and spec.count("{version}") == 1 for spec in rule["npm"].values()), path
        continue
    if "go" in rule:
        assert set(rule) == {"go"} and set(rule["go"]) == set(feature["sha256"]), path
        continue
    assert {"repository", "download"} <= set(rule) <= {"repository", "download", "checksum", "major"}, path
    assert rule.get("major") in (None, feature["version"].split(".")[0]), path
    downloads = rule["download"] if isinstance(rule["download"], dict) else {"": rule["download"]}
    if "" not in downloads:
        assert set(downloads) == set(feature["sha256"]), path
    for text in [*downloads.values(), rule.get("checksum", "")]:
        assert {field for _, field, _, _ in Formatter().parse(text) if field is not None} <= {"version", "arch", "download"}, path
    assert all("{version}" in text for text in downloads.values()), path

# A checksum file can list many downloads or hold only one checksum.
one, two = "1" * 64, "2" * 64
assert updater.published_checksum(f"{one}  tool.zip\n{two} *./other.zip\n", "other.zip") == two
assert updater.published_checksum(one.upper() + "\n", "tool.zip") == one
for text in (f"{one}  tool.zip", f"{one}  wanted\n{two}  wanted", "<html>wanted</html>", "", "short  wanted"):
    with check.assertRaisesRegex(ValueError, "No checksum"):
        updater.published_checksum(text, "wanted")

site = "https://example.com/{version}/tool-{arch}"
for version in ("1.9.0", "1.10.0", "1.11.0", "2.0.0"):
    for arch in updater.ARCHES:
        url = site.format(version=version, arch=arch)
        pages[url] = f"{version} {arch}".encode()
        pages[url + ".sha256"] = digest(pages[url]).encode()
old = {arch: digest(f"1.9.0 {arch}".encode()) for arch in updater.ARCHES}
api = "https://api.github.com/repos/example/tool/releases?per_page=25&page=1"
tool = {"version": "1.9.0", "sha256": old, "releases": {"repository": "example/tool", "download": site, "checksum": "{download}.sha256"}}

with patch.object(updater, "request", request):
    # The highest version wins, not the latest one. Previews, drafts and fresh releases wait.
    pages[api] = json.dumps([release("v1.9.1", 4), release("v2.0.0", 2), release("v1.10.0"), release("v1.11.0", prerelease=True),
                             release("v1.11.0-rc.1"), release("v1.11.0", draft=True), release("api/v3.0.0"), release("nightly")]).encode()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        write(root, "tool", **tool)
        write(root, "manual", version="1.0.0")
        write(root, "wrong", **dict(tool, version="1.10.0"))
        # --check finds a checksum that does not belong to the version, and changes nothing.
        before = (root / "features/tool/feature.json").read_text()
        pages[api] = json.dumps([*json.loads(pages[api]), release("v1.9.0")]).encode()
        updates, failed, log = run(root, check=True)
        assert not updates and set(failed) == {"wrong"} and "differ" in failed["wrong"]
        assert (root / "features/tool/feature.json").read_text() == before

        updates, failed, log = run(root)
        assert updates == [("Tool", "1.9.0", "1.10.0", "https://github.com/example/tool/releases/tag/v1.10.0")] and not failed
        assert "updated by hand: manual" in log
        feature = load_feature(root, "tool")
        assert feature["version"] == "1.10.0"
        assert feature["sha256"] == {arch: digest(f"1.10.0 {arch}".encode()) for arch in updater.ARCHES}
        # Only the version and checksums change.
        after = (root / "features/tool/feature.json").read_text()
        assert sum(a != b for a, b in zip(before.splitlines(), after.splitlines(), strict=True)) == 3
        assert run(root)[:2] == ([], {})

    # The list of a big project comes in parts, up to the current version. A part that breaks off is read again, and one that
    # never arrives stops only its own tool.
    with TemporaryDirectory() as tmp, patch.object(updater.time, "sleep"):
        root = Path(tmp)
        write(root, "tool", **tool)
        write(root, "zone", version="1.0.0", sha256=one, releases={"repository": "example/zone", "download": "https://example.com/{version}"})
        parts = {api: [release(f"v1.10.0-rc.{count}") for count in range(24)] + [release("v1.10.0")],
                 api[:-1] + "2": [release("v1.9.0")] * 25}
        broken = {api: 2, api.replace("tool", "zone"): 99}

        class Broken(Response):
            def read(self, *_):
                raise updater.HTTPException("the rest is missing")

        def unreliable(url, method="GET"):
            if broken.get(url):
                broken[url] -= 1
                return Broken()
            return request(url, method)

        with patch.dict(pages, {url: json.dumps(items).encode() for url, items in parts.items()}), \
                patch.object(updater, "request", unreliable):
            assert run(root, check=True, only=["tool"])[:2] == ([], {})
            broken[api] = 2
            updates, failed, _ = run(root)
        assert [item.new for item in updates] == ["1.10.0"] and set(failed) == {"zone"} and "the rest is missing" in failed["zone"]

    # A release without files for Linux gives way to the one before it, or to none.
    with TemporaryDirectory() as tmp, patch.dict(pages, {api: json.dumps([
            release("v3.0.0"), release("v1.10.0"), release("v1.9.0")]).encode()}):
        root = Path(tmp)
        write(root, "tool", **tool)
        updates, failed, log = run(root)
        assert [item.new for item in updates] == ["1.10.0"] and not failed and "skipped 3.0.0" in log
        assert run(root)[:2] == ([], {})
        write(root, "wrong", **dict(tool, releases={**tool["releases"], "checksum": "{download}.sum"}))
        assert "Cannot read" in run(root, only=["wrong"], check=True)[1]["wrong"]
        # A tool can stay on one major version, such as the one with long-term support.
        for major, new in (("1", ["1.10.0"]), ("3", [])):
            shutil.rmtree(root / "features/tool")
            write(root, "tool", **dict(tool, releases={**tool["releases"], "major": major}))
            updates, failed, log = run(root, only=["tool"])
            assert [item.new for item in updates] == new and ("skipped 3.0.0" in log) == (major == "3")

    # A download that differs from its published checksum changes nothing, and the others go on.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        write(root, "tool", **tool)
        hosted = "https://github.com/example/hosted/releases/download/rust-v{version}/hosted-{version}.tar"
        url = hosted.format(version="1.1.0")
        pages[url] = b"hosted"
        pages[api.replace("tool", "hosted")] = json.dumps([release("rust-v1.1.0", files=[url])]).encode()
        write(root, "hosted", version="1.0.0", sha256=one, releases={"repository": "example/hosted", "download": hosted})
        # Names that differ between architectures.
        write(root, "named", **dict(tool, releases={**tool["releases"], "download": {
            "amd64": site.replace("{arch}", "amd64"), "arm64": site.replace("{arch}", "arm64")}}))
        write(root, "typo", **dict(tool, releases={**tool["releases"], "checksums": "{download}.sha256"}))
        with patch.dict(pages, {site.format(version="1.10.0", arch="arm64"): b"changed"}):
            updates, failed, _ = run(root, only=["tool", "hosted", "typo"])
        assert [item.label for item in updates] == ["Hosted"] and load_feature(root, "hosted")["sha256"] == digest(b"hosted")
        assert set(failed) == {"tool", "typo"} and "but the download has" in failed["tool"] and "checksums" in failed["typo"]
        assert load_feature(root, "tool")["version"] == "1.9.0"
        assert [item.new for item in run(root, only=["named"])[0]] == ["1.10.0"]
        title, body = updater.describe([*updates, updater.Update("Tool", "1.9.0", "2.0.0")], failed)
        assert title == "chore(features): update Hosted and Tool"
        assert "| Tool | 1.9.0 | 2.0.0 (new major version) |" in body and "- `tool`: The published checksum" in body
        assert updater.describe(updates * 5, {})[0].endswith("update 5 tools")

    # A project without releases follows its branch, but never goes back.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        first, last = "a" * 40, "b" * 40
        archive = "https://codeload.github.com/example/theme/tar.gz/"
        pages.update({archive + first: b"first", archive + last: b"last"})
        write(root, "theme", version=first, sha256=digest(b"first"),
              source={"type": "github-archive", "repository": "example/theme", "ref": "main"})
        base = "https://api.github.com/repos/example/theme"
        pages[f"{base}/commits?sha=main&until=2026-12-21T00:00:00Z&per_page=1"] = json.dumps([{"sha": last}]).encode()
        assert run(root, check=True)[:2] == ([], {})
        pages[f"{base}/compare/{first}...{last}?per_page=1"] = b'{"status": "behind"}'
        assert run(root)[:2] == ([], {})
        pages[f"{base}/compare/{first}...{last}?per_page=1"] = b'{"status": "ahead"}'
        assert [item.new for item in run(root)[0]] == [last[:10]]
        assert load_feature(root, "theme")["sha256"] == digest(b"last")

    # npm has one package per architecture, or one version of the same package. Both checksums come from one download.
    def npm(name, latest, *versions, **fields):
        for version, days in versions:
            pages[f"https://npm/{name}/{version}"] = f"{name} {version}".encode()
        pages["https://registry.npmjs.org/" + name.replace("/", "%2f")] = json.dumps({
            "dist-tags": {"latest": latest}, "time": {version: release("", days)["published_at"] for version, days in versions},
            "versions": {version: {"dist": {"tarball": f"https://npm/{name}/{version}", "integrity": "sha512-" + base64.b64encode(
                hashlib.sha512(f"{name} {version}".encode()).digest()).decode(), **fields}} for version, _ in versions}}).encode()

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for cpu in ("x64", "arm64"):
            npm(f"@example/agent-{cpu}", "1.2.0", ("1.0.0", 30), ("1.1.0", 9), ("1.2.0", 1), ("1.3.0", 9), ("1.2.0-beta.1", 9))
        npm("@example/cli", "2.1.0", *((f"{number}-{cpu}", 9) for number in ("2.0.0", "2.1.0") for cpu in ("x64", "arm64")), ("2.1.0", 9))
        for name, spec, old in (("agent", "@example/agent-{}@{{version}}", "1.0.0"), ("cli", "@example/cli@{{version}}-{}", "2.0.0")):
            specs = {"amd64": spec.format("x64"), "arm64": spec.format("arm64")}
            write(root, name, version=old, releases={"npm": specs}, sha256={
                arch: digest(value.format(version=old).rpartition("@")[0].encode() + b" " + value.format(version=old).rpartition("@")[2].encode())
                for arch, value in specs.items()})
        assert run(root, check=True)[:2] == ([], {})
        assert [(item.label, item.new) for item in run(root)[0]] == [("Agent", "1.1.0"), ("Cli", "2.1.0")]
        assert load_feature(root, "cli")["sha256"]["arm64"] == digest(b"@example/cli 2.1.0-arm64")
        npm("@example/agent-x64", "1.1.0", ("1.1.0", 9), integrity="sha512-wrong")
        assert "does not match" in run(root, only=["agent"], check=True)[1]["agent"]

    # Go publishes its toolchains as modules. The hash of their files is in its checksum database.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        proxy, lookup = "https://proxy.golang.org/golang.org/toolchain/@v/", "https://sum.golang.org/lookup/golang.org/toolchain@"
        platforms = {arch: f"linux-{arch}" for arch in updater.ARCHES}
        archives = {}
        for version, days in (("1.27.5", 30), ("1.27.10", 9), ("1.28.0", 1)):
            for platform in platforms.values():
                full = f"v0.0.1-go{version}.{platform}"
                with zipfile.ZipFile(buffer := io.BytesIO(), "w") as archive:
                    archive.writestr("b", version)
                    archive.writestr("a", platform)
                files = f"{digest(platform.encode())}  a\n{digest(version.encode())}  b\n"
                hashed = base64.b64encode(hashlib.sha256(files.encode()).digest()).decode()
                archives[version, platform] = pages[f"{proxy}{full}.zip"] = buffer.getvalue()
                pages[f"{proxy}{full}.info"] = json.dumps({"Time": release("", days)["published_at"]}).encode()
                pages[f"{lookup}{full}"] = f"1\ngolang.org/toolchain {full} h1:{hashed}\n".encode()
        pages[proxy + "list"] = "\n".join([f"v0.0.1-go{version}.{platform}" for version, platform in archives] + [
            "v0.0.1-go1.28rc1.linux-amd64", "v0.0.1-go1.28rc1.linux-arm64", "v0.0.1-go1.27.11.linux-amd64"]).encode()
        write(root, "go", version="1.27.5", releases={"go": platforms},
              sha256={arch: digest(archives["1.27.5", platform]) for arch, platform in platforms.items()})
        assert run(root, check=True)[:2] == ([], {})
        assert [item.new for item in run(root)[0]] == ["1.27.10"]
        assert load_feature(root, "go")["sha256"]["arm64"] == digest(archives["1.27.10", "linux-arm64"])
        pages[f"{lookup}v0.0.1-go1.27.10.linux-arm64"] = b"golang.org/toolchain v0.0.1-go1.27.10.linux-arm64 h1:wrong\n"
        assert "does not match" in run(root, check=True)[1]["go"]

    # Packages of one APT repository. The ones that share $FEATURE_VERSION need every package in every architecture.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        apt = "https://apt.example.com/linux"
        pages[apt + "/gpg"] = b"key"
        script = 'apt-get install "engine=5:$FEATURE_VERSION-1~$release" "engine-cli=5:$FEATURE_VERSION-1~$release" "plugin.io=1.2.0-1~$release"\n'
        write(root, "engine", script, version="28.0.0", sha256=digest(b"key"), releases={"apt": apt, "suite": "noble"})
        for arch in updater.ARCHES:
            index = ""
            for package, versions in {"engine": ["28.0.0", "28.1.0", "28.2.0", "29.0.0~rc.1", "29.0.0", "29.1.0"],
                                      "engine-cli": ["28.0.0", "28.1.0", "28.2.0", "29.1.0"], "plugin.io": ["1.2.0", "1.10.0"]}.items():
                for version in versions:
                    if version == "28.2.0" and arch == "arm64":
                        continue
                    file = f"pool/{package}_{version}_{arch}.deb"
                    pages[f"{apt}/{file}"] = b""
                    if version == "29.1.0":
                        dates[f"{apt}/{file}"] = now
                    full = ("" if package == "plugin.io" else "5:") + version + "-1~ubuntu.24.04~noble"
                    index += f"Package: {package}\nVersion: {full}\nFilename: {file}\n\n"
            pages[f"{apt}/dists/noble/stable/binary-{arch}/Packages.gz"] = gzip.compress(index.encode())
        assert run(root, check=True)[:2] == ([], {})
        assert [tuple(item) for item in run(root)[0]] == [("Engine", "28.0.0", "28.1.0", ""), ("plugin.io", "1.2.0", "1.10.0", "")]
        assert load_feature(root, "engine")["version"] == "28.1.0"
        assert (root / "features/engine/install.sh").read_text() == script.replace("1.2.0", "1.10.0")
        pages[apt + "/gpg"] = b"another key"
        assert "signing key changed" in run(root)[1]["engine"]

print("Update rules verified.")
