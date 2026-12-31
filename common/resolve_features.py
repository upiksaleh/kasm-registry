"""Resolve image features for Docker, CI selection, launch forms and runtime tests."""

import argparse
import json
import os
import platform
import re
import shlex
import shutil
from pathlib import Path
from typing import NamedTuple, Optional


FOLDER = "features"
IMAGES = "images"
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
# The images of Kasm Technologies on Docker Hub. Their tags follow the version of Kasm.
KASM = "kasmweb/"
# A base that keeps its tag in every channel, such as ubuntu:24.04 or ghcr.io/example/desktop:2.
REFERENCE = r"[a-z0-9.-]+(?::[0-9]+)?(?:/[a-z0-9._-]+)*:[A-Za-z0-9_][A-Za-z0-9_.-]*"
# These repositories hold images on Kasm's small core from before the rename. Installed workspaces can still use them.
RETIRED = ("kasm-ubuntu-noble-desktop-zsh", "kasm-ubuntu-noble-desktop-zsh-omz")
REQUIRED = {"name", "description", "category"}
FIELDS = REQUIRED | {"depends", "without", "version", "sha256", "source", "releases", "shell", "settings", "on_demand", "opt_in"}
SCRIPTS = ("install.sh", "start.sh", "session.sh", "test.sh")
# The username and shell belong to every image. common/entrypoint.sh applies them.
BASE = "common"
SESSION = "/opt/codeup-kasm/session"
# Files that only the resolver, the tests or people read. install.sh never sees them.
DESCRIPTIONS = ("feature.json", "form.json", "start.sh", "session.sh", "test.sh", "README.md")
MACHINES = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value, re.ASCII) is not None


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate field")
    return data


def read_json(path):
    if not path.is_file() or path.resolve() != path.absolute():
        raise ValueError(f"Missing or invalid {path}")
    try:
        data = json.loads(path.read_text(), object_pairs_hook=unique)
    except ValueError as error:
        raise ValueError(f"{error} in {path}") from error
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path}")
    return data


def check_settings(settings, path):
    """Check the rules that common/settings.py applies to a setting at session start."""
    if not isinstance(settings, dict):
        raise ValueError(f"Invalid settings in {path}")
    for key, setting in settings.items():
        def check(valid, message):
            if not valid:
                raise ValueError(f"{message} for {key} in {path}")

        # Every key becomes an environment variable. This prefix keeps PATH and the like out of reach.
        check(matches(r"CODEUP_[A-Z][A-Z0-9_]*", key) and not key.startswith(("CODEUP_FORM_", "CODEUP_INSTALL_")),
              "Invalid setting name")
        check(isinstance(setting, dict), "Expected an object")
        unknown = sorted(setting.keys() - {"default", "values", "pattern", "file", "switch"})
        check(not unknown, f"Unknown field {', '.join(unknown)}")
        for field in setting.keys() - {"values"}:
            check(isinstance(setting[field], str) and setting[field] and setting[field].isprintable(), f"Invalid {field}")
        values, default = setting.get("values", []), setting.get("default")
        check(isinstance(values, list) and all(isinstance(value, str) and value and value != "default" for value in values)
              and len(set(values)) == len(values) and ("values" not in setting or values), "Invalid values")
        check("file" not in setting or matches(r"/[\w./-]*\{value\}[\w./-]*", setting["file"]), "Invalid file")
        check("switch" not in setting or matches(r"CODEUP_FORM_[A-Z][A-Z0-9_]*", setting["switch"]), "Invalid switch")
        try:
            pattern = re.compile(setting.get("pattern", ".*"), re.ASCII)
        except re.error:
            check(False, "Invalid pattern")
        # Without a pattern or file, values is the complete list.
        complete = values and not {"pattern", "file"} & setting.keys()
        check(default is None or default in values or (pattern.fullmatch(default) and not complete), "Invalid default")
    return settings


def load_feature(root, name):
    """Read and check features/<name>/feature.json. See features/README.md for the fields."""
    folder = root / FOLDER / name
    path = folder / "feature.json"
    data = read_json(path)
    for script in SCRIPTS:
        script = folder / script
        if script.is_symlink() or (script.exists() and not script.is_file()):
            raise ValueError(f"Invalid feature file: {script}")

    def check(valid, message):
        if not valid:
            raise ValueError(f"{message} in {path}")

    unknown = sorted(data.keys() - FIELDS)
    check(not unknown, f"Unknown field {', '.join(unknown)}")
    missing = sorted(REQUIRED - data.keys())
    check(not missing, f"Missing field {', '.join(missing)}")
    for field in ("name", "description"):
        check(isinstance(data[field], str) and data[field].strip() and data[field].isprintable(), f"Invalid {field}")
    check(matches(NAME, data["category"]), "Invalid category")
    for field in ("depends", "without"):
        names = data.setdefault(field, [])
        check(isinstance(names, list) and all(matches(NAME, item) for item in names)
              and len(set(names)) == len(names), f"Invalid {field}")

    check("shell" not in data or matches(NAME, data["shell"]), "Invalid shell")
    check_settings(data.setdefault("settings", {}), path)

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
    # Only .github/scripts/update_features.py reads the rest of it. Builds use the version and checksum above.
    check("releases" not in data or (isinstance(data["releases"], dict) and version and sha256 and "source" not in data),
          "releases needs version and sha256, and no source")
    if "on_demand" in data:
        check(data["on_demand"] is True, "Invalid on_demand")
        # Root runs this installer while the desktop user is active. It only gets a pinned download, or packages of the
        # Linux distribution, which APT checks itself.
        check((folder / "install.sh").exists() and ("version" not in data or sha256),
              "on_demand needs install.sh, and sha256 for a version")
        # The session is already running, so only session.sh can still take part.
        extra = (["without"] if data["without"] else []) + (["start.sh"] if (folder / "start.sh").exists() else [])
        check(not extra, f"on_demand does not support {', '.join(extra)}")
        check(data.get("shell", name) == name, "A shell with on_demand needs the name of its feature")
        # The file of a setting does not exist yet when the session checks the value.
        check(all("pattern" in setting for setting in data["settings"].values() if "file" in setting),
              "on_demand needs a pattern for a setting with file")
    # Only the catalog reads it. An image installs what its workspace asks for.
    check("opt_in" not in data or (data["opt_in"] is True and "on_demand" in data), "opt_in must be true and needs on_demand")
    return data


class OnDemand(NamedTuple):
    """What a session has to know to install a feature that its image does not have."""
    name: str
    label: str
    # The other features to install first, and the login shell that comes with it, if any.
    depends: tuple
    shell: Optional[str]


def on_demand_features(root, installed=()):
    """List what a session can add to an image, prerequisites first. Leave out what the image has or turns off."""
    found = {}
    off = {name for feature in installed for name in load_feature(root, feature)["without"]}

    def visit(name):
        feature = load_feature(root, name)
        if name in off:
            raise ValueError(f"{name} is turned off here, but a feature that sessions can install depends on it")
        if "on_demand" not in feature:
            raise ValueError(f"{name} needs on_demand too, because a feature that sessions can install depends on it")
        depends, shell = [], feature.get("shell")
        for dependency in feature["depends"]:
            if dependency in installed:
                shell = shell or load_feature(root, dependency).get("shell")
                continue
            if dependency not in found:
                visit(dependency)
            depends += [*found[dependency].depends, dependency]
            shell = shell or found[dependency].shell
        found[name] = OnDemand(name, feature["name"], tuple(dict.fromkeys(depends)), shell)

    for path in sorted((root / FOLDER).glob("*/feature.json")):
        name = path.parent.name
        if name not in installed and name not in off and name not in found and read_json(path).get("on_demand"):
            visit(name)
    return list(found.values())


def on_demand_setting(name):
    """Return the variable that picks a feature and its rules. Users can answer only when its switch is on."""
    suffix = "INSTALL_" + name.upper().replace("-", "_")
    return "CODEUP_" + suffix, {"default": "false", "values": ["true", "false"], "switch": "CODEUP_FORM_" + suffix}


def archive_source(root, name):
    """Return the GitHub repository and branch that CI follows, if the feature has one."""
    source = load_feature(root, name).get("source")
    return source and (source["repository"], source["ref"])


def archive_pin(root, name):
    """Return the checked-in commit and checksum of a feature that follows a GitHub branch."""
    feature = load_feature(root, name)
    return f"{feature['version']} {feature['sha256']}" if "source" in feature else None


def load_image(root, name):
    """Read and check images/<name>/image.json. See docs/images.md for the fields."""
    if not matches(NAME, name):
        raise ValueError(f"Invalid image name: {name!r}")
    if name in RETIRED:
        raise ValueError(f"Choose another name than {name}, which older workspaces still use")
    path = root / IMAGES / name / "image.json"
    data = read_json(path)

    def check(valid, message):
        if not valid:
            raise ValueError(f"{message} in {path}")

    fields = {"title", "description", "from"}
    unknown = sorted(data.keys() - fields)
    check(not unknown, f"Unknown field {', '.join(unknown)}")
    missing = sorted(fields - data.keys())
    check(not missing, f"Missing field {', '.join(missing)}")
    for field in ("title", "description"):
        check(isinstance(data[field], str) and data[field].strip() and data[field].isprintable(), f"Invalid {field}")
    parent = data["from"]
    check(isinstance(parent, str), "Invalid from")
    folder = path.parent
    # The prefix says that the image is one of Kasm's with our setup, in the same version.
    follows_kasm = name.startswith("kasm-")
    ours = not is_base(data)
    if own_dockerfile(root, name):
        check(not follows_kasm and not ours, "The Dockerfile in common/ builds every kasm- image and those on another one here. Remove the one")
        check((folder / "test.sh").is_file(), "An image with its own Dockerfile needs test.sh. Missing")
        check(not (folder / "features.txt").exists(), "The Dockerfile in common/ installs features. Remove Dockerfile or features.txt")
    if ours:
        check(parent != name and matches(NAME, parent) and (root / IMAGES / parent / "image.json").is_file(),
              f"Unknown image {parent!r} as from")
        # CI builds the bases first, then everything on top of those.
        check(is_base(read_json(root / IMAGES / parent / "image.json")),
              f"{parent} is built on another image here. Use its own base as from")
        check(name.startswith(parent + "-"), f"The folder name must start with {parent}-")
    elif has_tag(data):
        check(matches(REFERENCE, parent), "Invalid from")
        check(not follows_kasm, "Only images that follow Kasm's versions start with kasm-. Remove the tag or rename the folder")
    else:
        check(parent.startswith(KASM) and matches(NAME, parent.removeprefix(KASM)), "Only an image from Kasm goes without a tag as from")
        # The name says what is inside, such as Kasm's small core or its full desktop.
        expected = "kasm-" + parent.removeprefix(KASM)
        check(not follows_kasm or name == expected, f"The folder of {parent} must be {expected}")
    return data


def is_base(image):
    """Tell the images built on one from outside this repository from those built on another one here."""
    return "/" in image["from"] or has_tag(image)


def has_tag(image):
    """Tell whether every channel uses the same tag of the base. Without one, the tag follows the channel."""
    return ":" in image["from"]


def own_dockerfile(root, name):
    """Tell whether an image has its own Dockerfile. All others share the one in common/."""
    return (root / IMAGES / name / "Dockerfile").exists()


def load_images(root):
    """Return the image.json of every image, by the folder name that is also its name on Docker Hub."""
    images = {}
    for folder in sorted((root / IMAGES).iterdir()):
        # Git can leave empty folders of removed images behind.
        if folder.is_dir() and any(path.is_file() for path in folder.rglob("*")):
            images[folder.name] = load_image(root, folder.name)
    return images


def resolve_features(root, image):
    """Return the features that an image inherits and those it adds, in order. Prerequisites come first, once."""
    parent = load_image(root, image)["from"]
    if own_dockerfile(root, image):
        return [], []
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

    def read_list(name):
        manifest = root / IMAGES / name / "features.txt"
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

    # The features of a base outside this repository are unknown.
    inherited = read_list(parent) if (root / IMAGES / parent / "image.json").is_file() else []
    return inherited, read_list(image)


def session_features(root, features):
    """Leave out the features that others in the image turn off. Their settings and session scripts are not used."""
    off = {name for feature in features for name in load_feature(root, feature)["without"]}
    for name in sorted(off):
        feature = load_feature(root, name)
        if name not in features and "on_demand" in feature:
            continue
        if feature["depends"] or (root / FOLDER / name / "install.sh").exists():
            raise ValueError(f"Only features without an install.sh or depends can be turned off, not {name}")
    return [feature for feature in features if feature not in off]


def install_command(root, name, folder, pin=None):
    """Build the command that runs the install.sh in folder with the feature's version and checksum."""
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
    return f"{settings}bash {folder}/install.sh </dev/null"


def copy_installer(root, name, target):
    shutil.copytree(root / FOLDER / name, target, symlinks=True)
    for extra in DESCRIPTIONS:
        (target / extra).unlink(missing_ok=True)


def copy_script(root, name, script, target):
    source = root / FOLDER / name / script
    if source.exists():
        target.mkdir(exist_ok=True)
        shutil.copyfile(source, target / script)
        (target / script).chmod(0o755)


def stage_features(root, target, features, pins):
    """Copy the build inputs of one layer. Edits to other files keep its Docker cache."""
    target.mkdir(parents=True)
    commands = "set -eu\n"
    for name in features:
        if (root / FOLDER / name / "install.sh").exists():
            command = install_command(root, name, f"/features/{name}", pins.get(name))
            commands += f'echo "Installing {name}"\nwork=$(mktemp -d)\n(cd "$work" && {command})\nrm -rf "$work"\n'
            copy_installer(root, name, target / name)
    (target / "install.sh").write_text(commands)


def merge_settings(root, features):
    """Return the settings of an image in form order, with those of the features that a session can add.

    Every variable belongs to one feature.
    """
    path = root / BASE / "settings.json"
    settings = dict(check_settings(read_json(path), path))
    offered = on_demand_features(root, features)
    for name in [*features, *(feature.name for feature in offered)]:
        added = load_feature(root, name)["settings"]
        if name not in features:
            # The file comes with the feature, so only the pattern can be checked before.
            added = {key: {field: value for field, value in setting.items() if field != "file"} for key, setting in added.items()}
        repeated = sorted(settings.keys() & added.keys())
        if repeated:
            raise ValueError(f"{name} repeats the setting {', '.join(repeated)}")
        settings.update(added)
    settings.update(on_demand_setting(feature.name) for feature in offered)
    # The shell can also be one that the session installs, if the workspace allows that.
    shells = {feature.name: on_demand_setting(feature.name)[0] for feature in offered if feature.shell}
    if shells:
        settings["CODEUP_SHELL"] = {**settings["CODEUP_SHELL"], "installs": shells}
    return settings


def stage_session(root, target, features):
    """Write what a session needs at startup. The Dockerfile copies it to /opt/codeup-kasm/session."""
    target.mkdir(parents=True)
    (target / "settings.json").write_text(json.dumps(merge_settings(root, features), indent=2) + "\n")
    shells = [shell for shell in (load_feature(root, name).get("shell") for name in features) if shell]
    for file, lines in (("features.txt", features), ("shells.txt", shells)):
        (target / file).write_text("".join(line + "\n" for line in lines))
    for name in features:
        for script in ("start.sh", "session.sh"):
            copy_script(root, name, script, target / name)
    # common/install-features.sh reads this list. An image can still hold the files that its parent offered.
    offered = on_demand_features(root, features)
    # A dot stands for no shell and no prerequisites.
    (target / "on_demand.txt").write_text("".join(
        f"{name} {shell or '.'} {','.join(depends) or '.'} {label}\n" for name, label, depends, shell in offered))
    for name in (feature.name for feature in offered):
        copy_installer(root, name, target / "on_demand" / name)
        copy_script(root, name, "session.sh", target / "on_demand" / name)
        command = install_command(root, name, f"{SESSION}/on_demand/{name}")
        (target / "on_demand" / f"{name}.sh").write_text(f"{command}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="Folder under images/")
    parser.add_argument("--stage", type=Path, help="Write the build inputs of the image to this folder")
    args = parser.parse_args()
    # The features and images folders sit next to the folder of this script, in the repository and in the build.
    root = Path(__file__).resolve().parents[1]
    try:
        inherited, added = resolve_features(root, args.image)
    except ValueError as error:
        parser.error(str(error))
    for feature in added:
        print(feature)
    if args.stage:
        pins = json.loads(os.environ.get("FEATURE_VERSIONS") or "{}")
        # Bake passes the same pins to an image and its parent. Each one uses those of its own features.
        known = {path.parent.name for path in (root / FOLDER).glob("*/feature.json")}
        if not isinstance(pins, dict) or set(pins) - known:
            parser.error("FEATURE_VERSIONS must map known features to version pins")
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
            stage_features(root, args.stage / "features", added, pins)
            stage_session(root, args.stage / "session", session_features(root, inherited + added))
        except ValueError as error:
            parser.error(str(error))
