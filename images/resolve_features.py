"""Resolve workspace features for Docker, CI selection and runtime tests."""

import argparse
import json
import os
import platform
import re
import shlex
import shutil
from pathlib import Path


FOLDER = "features"
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
REQUIRED = {"name", "description", "category"}
FIELDS = REQUIRED | {"depends", "version", "sha256", "source"}
MACHINES = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII) is not None


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate field")
    return data


def load_feature(root, name):
    """Read and check features/<name>/feature.json. See features/README.md for the fields."""
    folder = root / FOLDER / name
    path = folder / "feature.json"
    if not path.is_file() or path.resolve() != path.absolute():
        raise ValueError(f"Missing or invalid {path}")
    for script in ("install.sh", "test.sh"):
        script = folder / script
        if script.is_symlink() or (script.exists() and not script.is_file()):
            raise ValueError(f"Invalid feature file: {script}")

    def check(valid, message):
        if not valid:
            raise ValueError(f"{message} in {path}")

    try:
        data = json.loads(path.read_text(), object_pairs_hook=unique)
    except ValueError as error:
        raise ValueError(f"{error} in {path}") from error
    check(isinstance(data, dict), "Expected an object")
    unknown = sorted(data.keys() - FIELDS)
    check(not unknown, f"Unknown field {', '.join(unknown)}")
    missing = sorted(REQUIRED - data.keys())
    check(not missing, f"Missing field {', '.join(missing)}")
    for field in ("name", "description"):
        check(isinstance(data[field], str) and data[field].strip() and data[field].isprintable(), f"Invalid {field}")
    check(matches(NAME, data["category"]), "Invalid category")
    depends = data.setdefault("depends", [])
    check(isinstance(depends, list) and all(matches(NAME, item) for item in depends)
          and len(set(depends)) == len(depends), "Invalid depends")

    checksum = r"[0-9a-f]{64}"
    version, sha256 = data.get("version"), data.get("sha256")
    check("version" not in data or matches(r"\w[\w.+-]*", version), "Invalid version")
    check("sha256" not in data or (version and (matches(checksum, sha256) or (
        isinstance(sha256, dict) and sha256 and set(sha256) <= set(MACHINES.values())
        and all(matches(checksum, value) for value in sha256.values())))), "Invalid sha256")
    if "source" in data:
        source = data["source"]
        check(isinstance(source, dict) and set(source) == {"type", "repository", "ref"}
              and source["type"] == "github-archive"
              and matches(r"[\w-]+/[\w-][\w.-]*", source["repository"])
              and matches(r"\w[\w./-]*", source["ref"]) and ".." not in source["ref"], "Invalid source")
        check(matches(r"[0-9a-f]{40}", version) and matches(checksum, sha256),
              "A source needs a commit as version and one sha256")
    return data


def archive_source(root, name):
    """Return the GitHub repository and branch that CI follows, if the feature has one."""
    source = load_feature(root, name).get("source")
    return source and (source["repository"], source["ref"])


def archive_pin(root, name):
    """Return the checked-in commit and checksum of a feature that follows a GitHub branch."""
    feature = load_feature(root, name)
    return f"{feature['version']} {feature['sha256']}" if "source" in feature else None


def resolve_features(root, workspace, core, variant):
    """Return ordered shared and variant features, installing prerequisites once."""
    for name in (workspace, core, variant):
        if not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", name):
            raise ValueError(f"Invalid image name: {name!r}")

    explicit = set()
    visiting = []
    resolved = {}

    def visit(feature, source):
        if not matches(NAME, feature):
            raise ValueError(f"Invalid feature in {source}: {feature!r}")
        if feature in visiting:
            raise ValueError("Dependency cycle: " + " -> ".join([*visiting, feature]))
        if feature in resolved:
            return
        try:
            depends = load_feature(root, feature)["depends"]
        except ValueError as error:
            raise ValueError(f"{error}, required by {source}") from error
        visiting.append(feature)
        for dependency in depends:
            visit(dependency, feature)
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

    recipe = root / "images/workspaces" / workspace
    shared = read_list(recipe / "features.txt")
    extra = read_list(recipe / "variants" / core / f"{variant}.txt")
    return shared, extra


def install_command(root, name, pin=None):
    """Build the line that runs a feature's install.sh with its version and checksum."""
    feature = load_feature(root, name)
    values = {"FEATURE_VERSION": feature.get("version"), "FEATURE_SHA256": feature.get("sha256")}
    if isinstance(values["FEATURE_SHA256"], dict):
        arch = MACHINES.get(platform.machine(), platform.machine())
        if arch not in values["FEATURE_SHA256"]:
            raise ValueError(f"No sha256 for {arch} in {name}")
        values["FEATURE_SHA256"] = values["FEATURE_SHA256"][arch]
    if "source" in feature:
        values["FEATURE_REPOSITORY"] = feature["source"]["repository"]
    if pin is not None:
        if "source" not in feature or not matches(r"[0-9a-f]{40} [0-9a-f]{64}", pin):
            raise ValueError(f"Invalid archive pin for {name}")
        values["FEATURE_VERSION"], values["FEATURE_SHA256"] = pin.split()
    settings = "".join(f"{key}={shlex.quote(value)} " for key, value in values.items() if value)
    return f'echo "Installing {name}"\n{settings}bash /features/{name}/install.sh </dev/null\n'


def stage_features(root, target, features, pins):
    """Copy the build inputs of one layer. Edits to other files keep its Docker cache."""
    target.mkdir(parents=True)
    commands = "set -eu\n"
    for name in features:
        folder = root / FOLDER / name
        if (folder / "install.sh").exists():
            commands += install_command(root, name, pins.get(name))
            shutil.copytree(folder, target / name, symlinks=True)
            for extra in ("feature.json", "test.sh", "README.md"):
                (target / name / extra).unlink(missing_ok=True)
    (target / "install.sh").write_text(commands)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace")
    parser.add_argument("core")
    parser.add_argument("variant")
    parser.add_argument("--stage", type=Path, help="Copy selected build inputs for each layer")
    args = parser.parse_args()
    # The features folder sits next to the folder of this script, in the repository and in the build.
    root = Path(__file__).resolve().parents[1]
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
        try:
            stage_features(root, args.stage / "shared", shared, pins)
            stage_features(root, args.stage / "variant", extra, pins)
        except ValueError as error:
            parser.error(str(error))
