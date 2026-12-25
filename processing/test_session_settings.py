"""Build the forms of invented features and check that mistakes in form.json are reported."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from session_settings import ROOT, all_settings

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
        write(f"images/common/{file}", (ROOT / "images/common" / file).read_text())
    write("images/core/noble/Dockerfile", "")
    write("images/core/noble/features.txt", "access\n")
    write("images/workspaces/desktop/Dockerfile", "")
    write("images/workspaces/desktop/features.txt", "")
    variant = "images/workspaces/desktop/variants/noble/shells.txt"
    write(variant, "prompt\nfish\n")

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
    assert list(images) == ["core-noble", "noble-desktop-shells"]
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
