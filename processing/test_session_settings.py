"""Build the forms of invented features and check that mistakes in form.json are reported."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from session_settings import ROOT, all_settings
from resolve_features import session_features, stage_session

check = TestCase()


def choice(value):
    return {"value": value, "label": value.title()}


with TemporaryDirectory() as tmp:
    root = Path(tmp)

    def write(path, content):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content if isinstance(content, str) else json.dumps(content))

    def feature(name, settings=None, form=None, **fields):
        write(f"features/{name}/feature.json",
              {"name": name.title(), "description": "Test", "category": "test", "settings": settings or {}, **fields})
        if form is not None:
            write(f"features/{name}/form.json", form)

    for file in ("settings.json", "form.json"):
        write(f"common/{file}", (ROOT / "common" / file).read_text())
    write("images/kasm-core/image.json", {"title": "Core", "description": "Test", "from": "kasmweb/core", "update": "kasm"})
    write("images/kasm-core/features.txt", "access\n")
    write("images/kasm-core-shells/image.json", {"title": "Shells", "description": "Test", "from": "kasm-core"})
    shells = "images/kasm-core-shells/features.txt"
    write(shells, "prompt\nfish\n")

    text = {"label": "Name", "help": "Help."}
    switch = {"default": "off", "values": ["on", "off"], "switch": "CODEUP_FORM_ACCESS"}
    access = {"form": {**text, "input_type": "select", "value": "off", "options": [choice("on"), choice("off")]},
              "page": {**text, "options": [choice("on"), choice("off"), choice("form")]}}
    color = {"pattern": "[a-z]+", "switch": "CODEUP_FORM_COLOR"}
    prompt = {"after": "CODEUP_SHELL", "form": {**text, "validator_regex_description": "Use a-z."},
              "page": {**text, "switch": text}}
    feature("access", {"CODEUP_ACCESS": switch}, {"CODEUP_ACCESS": access})
    feature("zsh", shell="zsh")
    feature("fish", shell="fish")
    feature("prompt", {"CODEUP_COLOR": color}, {"CODEUP_COLOR": prompt}, depends=["zsh"])

    # The form follows the feature list. The image name says nothing about zsh.
    images = all_settings(root)
    assert list(images) == ["kasm-core", "kasm-core-shells"]
    core, desktop = images.values()
    assert [field["key"] for field in core["form"]] == ["CODEUP_USERNAME", "CODEUP_ACCESS"]
    fields = {field["key"]: field for field in desktop["form"]}
    assert list(fields) == ["CODEUP_USERNAME", "CODEUP_SHELL", "CODEUP_COLOR", "CODEUP_ACCESS"]
    assert fields["CODEUP_SHELL"]["options"] == [
        {"label": "Workspace default", "value": "default"}, {"label": "Zsh", "value": "zsh"},
        {"label": "Fish", "value": "fish"}, {"label": "Bash", "value": "bash"}]
    assert fields["CODEUP_COLOR"]["validator_regex"] == "^([a-z]+)?$"
    assert desktop["switches"] == {"CODEUP_COLOR": "CODEUP_FORM_COLOR", "CODEUP_ACCESS": "CODEUP_FORM_ACCESS"}
    assert [field["key"] for field in desktop["page"]][2:] == ["CODEUP_COLOR", "CODEUP_FORM_COLOR", "CODEUP_ACCESS"]

    # A feature can turn another one off. Its settings and scripts are gone, also when the parent has them.
    write("features/access/start.sh", "")
    feature("fish", shell="fish", without=["access"])
    core, desktop = all_settings(root).values()
    assert "CODEUP_ACCESS" in core["switches"] and "CODEUP_ACCESS" not in desktop["switches"]
    assert not [field["key"] for field in desktop["form"] + desktop["page"] if "ACCESS" in field["key"]]
    assert session_features(root, ["access", "fish"]) == ["fish"]
    feature("fish", shell="fish", without=["zsh"])
    write("features/zsh/install.sh", "")
    with check.assertRaisesRegex(ValueError, "not zsh"):
        all_settings(root)
    feature("fish", shell="fish")

    # Every image offers the features that it does not have yet. An image with one built in passes it on.
    Path(root, "features/kube-tool").mkdir(parents=True)
    for script in ("install.sh", "session.sh"):
        write(f"features/kube-tool/{script}", "")
    feature("kube-tool", on_demand=True, version="1.0", sha256="a" * 64)
    core, desktop = all_settings(root).values()
    assert core["switches"]["CODEUP_INSTALL_KUBE_TOOL"] == "CODEUP_FORM_INSTALL_KUBE_TOOL"
    assert list(core["on_demand"]) == list(desktop["on_demand"]) == ["kube-tool"]
    assert core["on_demand"]["kube-tool"]["key"] == core["page"][-1]["key"] == "CODEUP_INSTALL_KUBE_TOOL"
    assert "CODEUP_INSTALL_KUBE_TOOL" not in [field["key"] for field in core["form"] + desktop["form"]]
    staged = root / "staged"
    stage_session(root, staged / "core", ["access"])
    assert (staged / "core/on_demand.txt").read_text() == "kube-tool Kube-Tool\n"
    assert sorted(path.name for path in (staged / "core/on_demand").rglob("*")) == ["install.sh", "kube-tool", "kube-tool.sh", "session.sh"]
    assert (staged / "core/on_demand/kube-tool/session.sh").stat().st_mode & 0o777 == 0o755
    write(shells, "prompt\nfish\nkube-tool\n")
    core, desktop = all_settings(root).values()
    assert list(core["on_demand"]) == ["kube-tool"] and not desktop["on_demand"] and "kube-tool" in desktop["installed"]
    assert not [key for key in desktop["switches"] if "INSTALL" in key]
    stage_session(root, staged / "desktop", ["access", "kube-tool"])
    assert (staged / "desktop/on_demand.txt").read_text() == "" and not (staged / "desktop/on_demand").exists()
    assert "INSTALL" not in (staged / "desktop/settings.json").read_text()

    def rejects(error, form, settings=None):
        feature("access", settings or {"CODEUP_ACCESS": switch}, form)
        with check.assertRaisesRegex(ValueError, error):
            all_settings(root)

    def changed(side, **fields):
        return {"CODEUP_ACCESS": {**access, side: {**access[side], **fields}}}

    rejects("must describe CODEUP_ACCESS", {})
    rejects("must describe CODEUP_ACCESS", {"CODEUP_OTHER": access})
    rejects("Expected form and page", {"CODEUP_ACCESS": {"form": access["form"]}})
    rejects("Unknown field", changed("form", lable="Access"))
    rejects("Missing label or help", changed("page", help=""))
    rejects("Invalid value", changed("form", value="on"))
    rejects("The image rejects maybe", changed("form", options=[choice("off"), choice("maybe")]))
    rejects("needs one on the page", changed("page", options=[choice("on"), choice("off")]))
    rejects("follows CODEUP_MISSING", {"CODEUP_ACCESS": {**access, "after": "CODEUP_MISSING"}})
    rejects("repeats the setting CODEUP_COLOR", {"CODEUP_COLOR": prompt}, {"CODEUP_COLOR": color})
    feature("access", {"CODEUP_ACCESS": switch}, {"CODEUP_ACCESS": access})

    # Unused features are checked too.
    feature("unused", {"CODEUP_UNUSED": {}}, {})
    with check.assertRaisesRegex(ValueError, "must describe CODEUP_UNUSED"):
        all_settings(root)
