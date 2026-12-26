import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
import legacy_images
from resolve_features import FOLDER, IMAGES, load_images, on_demand_features, own_dockerfile, resolve_features


INPUTS = ("common/", "images/", "features/")
VERSIONS = "common/versions.json"


def git(*args):
    return subprocess.check_output(["git", *args])


def batches(rows):
    # Each reusable workflow expands a separate matrix of at most 256 jobs.
    return [{"batch": i // 256 + 1, "entries": json.dumps(rows[i:i + 256], separators=(",", ":"))}
            for i in range(0, len(rows), 256)]


def changed_images(before, after):
    paths = git("diff", "--name-only", "--no-renames", "-z", before, after, "--", *INPUTS)
    return select_images(paths)


def superseded(built, tip):
    ancestry = subprocess.run(["git", "merge-base", "--is-ancestor", built, tip])
    if ancestry.returncode == 1:
        return None
    ancestry.check_returncode()
    # Count later changes even if another push reverted them before this job ran.
    paths = git("log", "--first-parent", "--diff-merges=first-parent", "--format=",
                "--name-only", "--no-renames", "-z", f"{built}..{tip}", "--", *INPUTS)
    return {row["image"] for row in select_images(paths)}


def can_promote(images, built, tip):
    newer = superseded(built, tip)
    return newer is not None and (not newer if images is None else newer.isdisjoint(images))


def discover_images(root=Path(".")):
    """Describe build inputs once for selection, releases and Docker Hub overviews."""
    if (root / legacy_images.FOLDER).is_dir():
        return legacy_images.discover_images(root)
    # Every image carries the installers that a session can run.
    shared = ["common/", *(f"{FOLDER}/{feature.name}/" for feature in on_demand_features(root))]
    images = load_images(root)
    rows = []
    for name, image in images.items():
        inherited, added = resolve_features(root, name)
        folders = [name, image["from"]] if image["from"] in images else [name]
        inputs = [*shared, *(f"{IMAGES}/{folder}/" for folder in folders),
                  *(f"{FOLDER}/{feature}/" for feature in inherited + added)]
        if own_dockerfile(root, name):
            inputs = [f"{IMAGES}/{name}/"]
        row = {"image": name, **{key: image[key] for key in ("title", "description", "from")}, "features": added}
        if "version" in image:
            # A custom image has its own version and schedule. The others follow Kasm.
            row.update(version=image["version"], update=image["update"])
        rows.append((row, inputs))
    return rows


def select_images(paths=None, *, revision="HEAD", root=Path(".")):
    # Use the same dependency graph for push selection and scheduled comparisons.
    if paths is None:
        entries = git("ls-tree", "-rz", revision, "--", *INPUTS).split(b"\0")
        tree = {os.fsdecode(entry.split(b"\t", 1)[1]): entry for entry in entries if entry}
        changed = tree.keys()
    else:
        changed = set(os.fsdecode(paths).split("\0"))
    selected = []
    for row, inputs in discover_images(root):
        prefixes = tuple(path for path in inputs if path.endswith("/"))
        # These do not reach an image. form.json only describes the launch form. See features/README.md.
        ignored = {VERSIONS, *(prefix + name for prefix in prefixes for name in ("README.md", "form.json"))}
        matches = [path for path in changed - ignored if path in inputs or path.startswith(prefixes)]
        if paths is None:
            records = b"\0".join(tree[path] for path in sorted(matches))
            row["recipe"] = hashlib.sha256(records).hexdigest()
        if paths is None or matches or (VERSIONS in changed and "version" not in row):
            selected.append(row)
    return selected


def repository_exists(name):
    """Ask Docker Hub without signing in, as the catalog does. A private repository also counts as missing."""
    url = f"https://hub.docker.com/v2/namespaces/codeupid/repositories/{name}"
    for wait in (2, 10, 0):
        try:
            with urlopen(url, timeout=20):
                return True
        except HTTPError as error:
            if error.code == 404:
                return False
            problem = error
        except URLError as error:
            problem = error
        time.sleep(wait)
    raise RuntimeError(f"Cannot check codeupid/{name} on Docker Hub: {problem}")


def push_images():
    before = os.environ["BEFORE"]
    default = os.environ["DEFAULT_BRANCH"]
    if before == "0" * 40:
        if os.environ["GITHUB_REF_NAME"] == default:
            before = git("hash-object", "-t", "tree", "/dev/null").decode().strip()
        else:
            before = git("merge-base", "HEAD", f"origin/{default}").decode().strip()
    elif subprocess.call(["git", "cat-file", "-e", before]) != 0:
        # A force push can leave the previous tip outside the checkout history.
        git("fetch", "--no-tags", "origin", before)
    return changed_images(before, "HEAD")


if __name__ == "__main__":
    print(json.dumps(push_images()))
