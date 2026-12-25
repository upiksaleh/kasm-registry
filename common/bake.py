"""Print a Bake file with one target per image.

python3 -B common/bake.py | docker buildx bake -f - --load kasm-core-ubuntu-noble

Without --base, Bake also builds the parent of an image if it is one of ours. KASM_TAG selects another tag of Kasm's images.
"""

import argparse
import json
import os
from pathlib import Path

from resolve_features import load_images, own_dockerfile


def definition(root, base=None):
    images = load_images(root)
    tag = os.environ.get("KASM_TAG") or json.loads((root / "common/versions.json").read_text())["default"]
    args = {name: value for name in ("FEATURE_VERSIONS", "APT_SNAPSHOT") if (value := os.environ.get(name))}
    targets = {}
    for name, image in images.items():
        parent = image["from"]
        if parent in images:
            parent = f"target:{parent}"
        else:
            # Custom images name the tag of their base.
            parent = f"docker-image://{parent}" + ("" if "version" in image else f":{tag}")
        targets[name] = {
            "context": "common",
            "contexts": {"base": base or parent, "features": "features", "images": "images"},
            "args": {"IMAGE": name, **args},
            "tags": [f"codeupid/{name}:local"],
        }
        if own_dockerfile(root, name):
            targets[name] |= {"context": f"images/{name}", "contexts": {"base": base or parent, "common": "common"},
                              "args": {"VERSION": image["version"]}}
    return {"target": targets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", help="Bake context to use as the parent of the image, such as a digest")
    print(json.dumps(definition(Path(__file__).resolve().parents[1], parser.parse_args().base), indent=2))
