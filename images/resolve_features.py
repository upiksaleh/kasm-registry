"""Resolve workspace features for Docker, CI selection and runtime tests."""

import argparse
import re
import shutil
from pathlib import Path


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
        for layer, features in (("shared", shared), ("variant", extra)):
            target = args.stage / layer
            target.mkdir(parents=True)
            (target / "order.txt").write_text("".join(f"{name}\n" for name in features))
            for feature in features:
                shutil.copytree(root / "features" / feature, target / feature, symlinks=True)
