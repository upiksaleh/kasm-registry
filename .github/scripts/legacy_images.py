"""Read stable releases of the core made before every image had its own folder in images/.

A stable image keeps its released Git revision until someone runs the image workflow with mode release.
Until then CI rebuilds it from that revision when Kasm updates its image. The Zsh desktops of those releases have
other names on Docker Hub now, so only the core is left. Delete this file and its uses in changed_images.py,
release_images.py and build-image-batch.yml once the stable tag of kasm-core-ubuntu-noble was built from a revision
that has the common/ folder.
"""

import json
import re

FOLDER = "images/core"


def feature_inputs(root, core):
    """List the feature folders that count as inputs. The first releases had no features in the core."""
    folder = root / "features"

    def read(name):
        return json.loads((folder / name / "feature.json").read_text())

    names = {path.parent.name for path in folder.glob("*/feature.json") if read(path.parent.name).get("on_demand")}
    manifest = root / FOLDER / core / "features.txt"
    if not manifest.exists():
        return names, []
    pending = [line.partition("#")[0].strip() for line in manifest.read_text().splitlines()]
    while pending:
        name = pending.pop()
        if name and name not in names:
            names.add(name)
            pending += read(name).get("depends", [])
    return names, ["images/resolve_features.py", "images/test-features.sh"]


def discover_images(root):
    rows = []
    for dockerfile in sorted((root / FOLDER).glob("*/Dockerfile")):
        core = dockerfile.parent.name
        description = re.search(r"^# description: (.+)$", dockerfile.read_text(), re.MULTILINE)[1].strip()
        features, scripts = feature_inputs(root, core)
        # The recipe label on Docker Hub is a checksum of these files.
        inputs = ["images/docker-bake.hcl", "images/.dockerignore", "images/common/", f"{FOLDER}/{core}/", *scripts,
                  *(f"features/{name}/" for name in features)]
        rows.append(({"image": f"kasm-core-{core}", "title": core.replace("-", " ").title() + " Core",
                      "description": description, "from": f"kasmweb/core-{core}", "legacy": core, "features": []}, inputs))
    return rows


def bake_file(root, row, base, snapshot):
    """Describe the build that images/docker-bake.hcl had for the core."""
    tag = base.partition(":")[2]
    contexts = {"features": "features"} if (root / "features").is_dir() else {}
    return {"target": {row["image"]: {
        "context": "images", "dockerfile": f"core/{row['legacy']}/Dockerfile", "contexts": contexts,
        "args": {"KASM_TAG": tag, "APT_SNAPSHOT": snapshot}}}}
