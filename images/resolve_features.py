"""Resolve workspace features for Docker, CI selection and runtime tests."""

import argparse
import json
import os
import re
import shutil
from pathlib import Path


def feature_source(folder):
    path = folder / "source.json"
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Invalid source: {path}")
    data = json.loads(path.read_text())
    if (not isinstance(data, dict) or data.get("type") != "github-archive"
            or not isinstance(data.get("repository"), str) or not isinstance(data.get("ref"), str)
            or not re.fullmatch(r"[\w-]+/[\w-][\w.-]*", data.get("repository", ""), re.ASCII)
            or not re.fullmatch(r"[\w][\w./-]*", data.get("ref", ""), re.ASCII)
            or ".." in data["ref"]):
        raise ValueError(f"Invalid GitHub archive source: {path}")
    return data["repository"], data["ref"]


def resolve_features(root, workspace, core, variant):
    """Return ordered shared and variant features, installing prerequisites once."""
    for name in (workspace, core, variant):
        if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", name):
            raise ValueError(f"Invalid image name: {name!r}")

    explicit = set()
    visiting = []
    resolved = {}

    def visit(feature, source):
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*", feature):
            raise ValueError(f"Invalid feature in {source}: {feature!r}")
        if feature in visiting:
            raise ValueError("Dependency cycle: " + " -> ".join([*visiting, feature]))
        if feature in resolved:
            return

        setup = root / "features" / feature / "setup.sh"
        if not setup.is_file() or setup.resolve() != setup.absolute():
            raise ValueError(f"Missing or invalid {setup} required by {source}")
        for name in ("test.sh", "version.txt"):
            path = setup.with_name(name)
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f"Invalid feature file: {path}")
        visiting.append(feature)
        for line in setup.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                break
            if line.startswith("# deps:"):
                for dependency in line.removeprefix("# deps:").split():
                    visit(dependency, setup)
        visiting.pop()
        resolved[feature] = None

    def read_list(manifest):
        if not manifest.is_file() or manifest.resolve() != manifest.absolute():
            raise ValueError(f"Missing or invalid {manifest}")
        start = len(resolved)
        for line in manifest.read_text().splitlines():
            feature = line.partition("#")[0].strip()
            if not feature:
                continue
            if feature in explicit:
                raise ValueError(f"Duplicate feature in {manifest}: {feature}")
            explicit.add(feature)
            visit(feature, manifest)
        return list(resolved)[start:]

    recipe = root / "workspaces" / workspace
    shared = read_list(recipe / "features.txt")
    extra = read_list(recipe / "variants" / core / f"{variant}.txt")
    return shared, extra


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace")
    parser.add_argument("core")
    parser.add_argument("variant")
    parser.add_argument("--stage", type=Path, help="Copy selected build inputs for each layer")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        shared, extra = resolve_features(root, args.workspace, args.core, args.variant)
    except ValueError as error:
        parser.error(str(error))
    for feature in shared + extra:
        print(feature)
    if args.stage:
        pins = json.loads(os.environ.get("FEATURE_VERSIONS") or "{}")
        if not isinstance(pins, dict) or set(pins).difference(shared + extra):
            parser.error("FEATURE_VERSIONS must map selected features to version pins")
        snapshot = os.environ.get("APT_SNAPSHOT")
        if snapshot and not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", snapshot):
            parser.error("Invalid APT snapshot ID")
        args.stage.mkdir(parents=True, exist_ok=True)
        # Noble's APT lacks a snapshot URL for the ARM ports mirror.
        (args.stage / "apt.conf").write_text(
            f'APT::Snapshot "{snapshot}";\n'
            'APT::Update::Error-Mode "any";\n'
            'Acquire::Snapshots::URI::Host::ports.ubuntu.com "https://snapshot.ubuntu.com/ubuntu/@SNAPSHOTID@/";\n'
            if snapshot else "")
        for layer, features in (("shared", shared), ("variant", extra)):
            target = args.stage / layer
            target.mkdir(parents=True)
            (target / "order.txt").write_text("".join(f"{name}\n" for name in features))
            for feature in features:
                folder = root / "features" / feature
                source = feature_source(folder)
                dest = target / feature
                shutil.copytree(folder, dest, symlinks=True)
                (dest / "test.sh").unlink(missing_ok=True)
                if feature in pins:
                    pin = pins[feature]
                    if not source or not isinstance(pin, str) or not re.fullmatch(r"[0-9a-f]{40} [0-9a-f]{64}", pin):
                        parser.error(f"Invalid archive pin for {feature}")
                    (dest / "version.txt").write_text(pin + "\n")
