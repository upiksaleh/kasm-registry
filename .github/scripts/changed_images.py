import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "images"))
import legacy_images
import resolve_features


INPUTS = ("images/", "features/")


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


def feature_layout(root):
    """Pick the reader for a checkout. Released stable recipes can predate features/."""
    old = (root / legacy_images.FOLDER).is_dir() and not (root / resolve_features.FOLDER).is_dir()
    return legacy_images if old else resolve_features


def discover_images(root=Path(".")):
    """Describe build inputs once for selection, releases and Docker Hub overviews."""
    targets = {}
    layout = feature_layout(root)
    images = root / "images"
    # Every image carries the installers that a session can run. Older releases have none.
    shared = ["images/docker-bake.hcl", "images/.dockerignore", "images/common/",
              *(f"{resolve_features.FOLDER}/{feature}/" for feature in resolve_features.on_demand_features(root))]

    def add(name, target, inputs, features=None, **args):
        for part in (name, *args.values()):
            if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", part):
                raise ValueError(f"Invalid image name: {part!r}")
        if name in targets:
            raise ValueError(f"Duplicate image name: {name!r}")
        row = {"image": name, "target": target, **args}
        if features:
            row["features"] = features
        targets[name] = (row, inputs)

    for dockerfile in images.glob("*/Dockerfile"):
        if dockerfile.is_file() and dockerfile.resolve() == dockerfile.absolute():
            folder = dockerfile.parent
            add(folder.name, "standalone", [f"images/{folder.name}/", "images/docker-bake.hcl"])

    cores = {}
    for dockerfile in (images / "core").glob("*/Dockerfile"):
        if not dockerfile.is_file() or dockerfile.resolve() != dockerfile.absolute():
            continue
        folder = dockerfile.parent
        cores[folder.name] = [*shared, f"images/core/{folder.name}/"]
        features = []
        # Releases from before the core had features keep the inputs that their recipe label was made from.
        if resolve_features.core_manifest(root, folder.name).exists():
            features, _ = resolve_features.resolve_features(root, "core", folder.name)
            cores[folder.name] += ["images/resolve_features.py", "images/test-features.sh",
                                   *(f"{resolve_features.FOLDER}/{feature}/" for feature in features)]
        add(f"core-{folder.name}", "core", cores[folder.name], features, core=folder.name)

    for manifest in (images / "workspaces").glob("*/variants/*/*.txt"):
        core, workspace = manifest.parents[0], manifest.parents[2]
        variant = manifest.stem
        if core.name not in cores:
            raise ValueError(f"Missing core for {manifest}")
        dockerfile = workspace / "Dockerfile"
        if not dockerfile.is_file() or dockerfile.is_symlink():
            raise ValueError(f"Missing or invalid {dockerfile}")
        common, extra = layout.resolve_features(root, workspace.name, core.name, variant)
        inputs = [*cores[core.name], f"images/workspaces/{workspace.name}/", str(manifest.relative_to(root)),
                  "images/resolve_features.py", "images/test-features.sh",
                  *(f"{layout.FOLDER}/{feature}/" for feature in common + extra)]
        name = f"{core.name}-{workspace.name}-{variant}"
        add(name, "workspace", inputs, common + extra, core=core.name, workspace=workspace.name, variant=variant)

    return [targets[name] for name in sorted(targets)]


def recipe_file(row):
    root = Path("images")
    if row["target"] == "workspace":
        return root / "workspaces" / row["workspace"] / "variants" / row["core"] / (row["variant"] + ".txt")
    if row["target"] == "core":
        return root / "core" / row["core"] / "Dockerfile"
    return root / row["image"] / "Dockerfile"


def image_metadata(row):
    if row["target"] == "core":
        title = row["core"].replace("-", " ").title() + " Core"
    elif row["target"] == "workspace":
        title = f"{row['core']} {row['workspace']} ({row['variant']})".replace("-", " ").title()
    else:
        title = row["image"].replace("-", " ").title()
    fields = {}
    for line in recipe_file(row).read_text().splitlines():
        match = re.fullmatch(r"# (title|description): (.+)", line)
        if match:
            fields[match[1]] = match[2].strip()
    title = fields.get("title", title)
    return title, fields.get("description", f"{title} for Kasm Workspaces.")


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
        ignored = set()
        if row["target"] != "standalone":
            # Neither file reaches an image. form.json only describes the launch form. See features/README.md.
            ignored = {prefix + name for prefix in prefixes for name in ("README.md", "form.json")}
        # A workspace shares all its assets except the other variant manifests.
        variants = f"images/workspaces/{row['workspace']}/variants/" if "workspace" in row else None
        matches = [path for path in changed - ignored if path in inputs or (
            path.startswith(prefixes) and not (variants and path.startswith(variants)))]
        if paths is None:
            records = b"\0".join(tree[path] for path in sorted(matches))
            row["recipe"] = hashlib.sha256(records).hexdigest()
        if paths is None or matches or (row["target"] != "standalone" and "images/versions.json" in changed):
            selected.append(row)
    return selected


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
