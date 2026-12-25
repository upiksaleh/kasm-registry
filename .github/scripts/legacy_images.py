"""Read recipes released before features moved from images/features/ to features/.

A stable image keeps its released Git revision until someone runs the image workflow
with mode release. Delete this file and feature_layout() in changed_images.py once every
stable tag on Docker Hub was built from a revision that has the features/ folder.
"""

FOLDER = "images/features"


def resolve_features(root, workspace, core, variant):
    """Order features by the "# deps:" comment in setup.sh. CI checked these lists before their release."""
    resolved = {}

    def visit(feature):
        if feature in resolved:
            return
        for line in (root / FOLDER / feature / "setup.sh").read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                break
            if line.startswith("# deps:"):
                for dependency in line.removeprefix("# deps:").split():
                    visit(dependency)
        resolved[feature] = None

    def read_list(manifest):
        start = len(resolved)
        for line in manifest.read_text().splitlines():
            feature = line.partition("#")[0].strip()
            if feature:
                visit(feature)
        return list(resolved)[start:]

    recipe = root / "images/workspaces" / workspace
    return read_list(recipe / "features.txt"), read_list(recipe / "variants" / core / f"{variant}.txt")


def archive_pin(root, name):
    folder = root / FOLDER / name
    return (folder / "version.txt").read_text().strip() if (folder / "source.json").exists() else None
