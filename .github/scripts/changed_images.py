import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "images"))
from resolve_features import resolve_features


def git(*args):
    return subprocess.check_output(["git", *args])


def changed_images(before, after):
    paths = git("diff", "--name-only", "--no-renames", "-z", before, after, "--", "images/")
    return select_images(paths)


def can_promote(image, built, tip):
    ancestry = subprocess.run(["git", "merge-base", "--is-ancestor", built, tip])
    if ancestry.returncode == 1:
        return False
    ancestry.check_returncode()
    # Count later changes even if another push reverted them before this job ran.
    paths = git("log", "--first-parent", "--diff-merges=first-parent", "--format=",
                "--name-only", "--no-renames", "-z", f"{built}..{tip}", "--", "images/")
    return all(row["image"] != image for row in select_images(paths))


def select_images(paths):
    changed = set(os.fsdecode(paths).split("\0"))
    root = Path("images")
    targets = {}
    shared = ["images/docker-bake.hcl", "images/.dockerignore", "images/common/"]

    def add(name, target, inputs, **args):
        for part in (name, *args.values()):
            if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", part):
                raise ValueError(f"Invalid image name: {part!r}")
        if name in targets:
            raise ValueError(f"Duplicate image name: {name!r}")
        prefixes = tuple(path for path in inputs if path.endswith("/"))
        targets[name] = None
        # Standalone Dockerfiles can copy their entire context, including documentation.
        docs = {prefix + "README.md" for prefix in prefixes} if target != "standalone" else set()
        if any(path in inputs or path.startswith(prefixes) for path in changed - docs):
            targets[name] = {"image": name, "target": target, **args}
            if "images/features/prompts/oh-my-zsh/" in inputs:
                targets[name]["omz"] = True

    for dockerfile in root.glob("*/Dockerfile"):
        if dockerfile.is_file() and dockerfile.resolve() == dockerfile.absolute():
            folder = dockerfile.parent
            add(folder.name, "standalone", [f"{folder}/", "images/docker-bake.hcl"])

    cores = {}
    for dockerfile in (root / "core").glob("*/Dockerfile"):
        if not dockerfile.is_file() or dockerfile.resolve() != dockerfile.absolute():
            continue
        folder = dockerfile.parent
        cores[folder.name] = [*shared, f"{folder}/"]
        add(f"core-{folder.name}", "core", cores[folder.name], core=folder.name)

    for manifest in (root / "workspaces").glob("*/variants/*/*.txt"):
        core, workspace = manifest.parents[0], manifest.parents[2]
        variant = manifest.stem
        if core.name not in cores:
            raise ValueError(f"Missing core for {manifest}")
        dockerfile = workspace / "Dockerfile"
        if not dockerfile.is_file() or dockerfile.is_symlink():
            raise ValueError(f"Missing or invalid {dockerfile}")
        common, extra = resolve_features(root, workspace.name, core.name, variant)
        inputs = [
            *cores[core.name], str(dockerfile), f"{dockerfile}.dockerignore",
            f"{workspace}/features.txt", f"{workspace}/test.sh",
            str(manifest), "images/resolve_features.py",
            *(f"images/features/{feature}/" for feature in common + extra),
        ]
        add(f"{core.name}-{workspace.name}-{variant}", "workspace", inputs,
            core=core.name, workspace=workspace.name, variant=variant)

    return [targets[name] for name in sorted(targets) if targets[name]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--can-promote", metavar="IMAGE", help="Check the built image against FETCH_HEAD")
    args = parser.parse_args()
    if args.can_promote:
        print(json.dumps(can_promote(args.can_promote, "HEAD", "FETCH_HEAD")))
        sys.exit()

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
    print(json.dumps(changed_images(before, "HEAD")))
