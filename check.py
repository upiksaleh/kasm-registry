import json
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

if len(sys.argv) > 1:
    base = sys.argv[1].rstrip("/") + "/"
else:
    base = subprocess.check_output(
        ["node", "-p", "require('./site/next.config.js').env.listUrl"],
        cwd=Path(__file__).parent, text=True,
    ).strip()


def fetch(path):
    with urlopen(base + path, timeout=10) as response:
        return response.read()


assert b"1.1" in fetch("versions.txt").splitlines()
catalog = json.loads(fetch("1.1/list.json"))
assert catalog["list_url"] == base
assert catalog["icon"] == base + "1.1/icon.svg"
assert fetch("1.1/icon.svg").startswith(b"<svg")
assert b"Workspace Registry Link" in fetch("1.1/")
assert catalog["workspacecount"] == len(catalog["workspaces"]) > 0
versions = set()
channels = set()
for workspace in catalog["workspaces"]:
    assert len(workspace["sha"]) == 40
    architectures = workspace["architecture"]
    assert architectures and set(architectures) <= {"amd64", "arm64"}
    assert len(architectures) == len(set(architectures))
    assert fetch("1.1/icons/" + workspace["image_src"])
    versions.update(item["version"] for item in workspace["compatibility"])
    for entry in workspace["compatibility"]:
        assert type(entry["uncompressed_size_mb"]) is int and entry["uncompressed_size_mb"] > 0
        if "available_tags" in entry:
            assert entry["image"].rsplit(":", 1)[1] in entry["available_tags"]
            channels.update(entry["available_tags"])
assert set(catalog["channels"]) == channels
assert catalog["default_channel"] in (channels or {None})
assert sorted(versions) == json.loads(fetch("1.1/versions.json"))["versions"]
print("Registry URL, catalog, versions, and workspace icons verified.")
