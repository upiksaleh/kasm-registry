"""Print the session settings of every image in this repository as JSON.

They come from the image's feature list, so the launch form and the New page always match it.
features/README.md describes the fields of feature.json and form.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "images"), str(ROOT / ".github/scripts")]
from changed_images import discover_images
from resolve_features import (BASE, FOLDER, check_settings, load_feature, merge_settings, on_demand_features, on_demand_setting,
                              read_json, resolve_features, session_features)

# Kasm's launch form fields and their empty values.
FIELD = {"label": None, "value": None, "input_type": "text", "required": False, "allow_saving": True,
         "placeholder": None, "help": None, "options": [], "validator_regex": None,
         "validator_regex_description": None, "display_if": None}
PAGE = {"label", "help", "input_type", "options", "validator_regex_description", "switch"}


def load_form(folder, settings):
    """Read form.json and check it against the settings that the image accepts."""
    path = folder / "form.json"
    if not settings and not path.exists():
        return {}
    form = read_json(path)
    if form.keys() != settings.keys():
        raise ValueError(f"{path} must describe {', '.join(settings) or 'no settings'}")
    for key, entry in form.items():
        def check(valid, message):
            if not valid:
                raise ValueError(f"{message} for {key} in {path}")

        check(isinstance(entry, dict) and {"form", "page"} <= entry.keys() <= {"form", "page", "after"}, "Expected form and page")
        field, page, setting = entry["form"], entry["page"], settings[key]
        check(field.keys() <= FIELD.keys() - {"validator_regex"} and page.keys() <= PAGE, "Unknown field")
        check(field.get("label") and field.get("help") and page.get("label") and page.get("help"), "Missing label or help")
        choices = [option["value"] for option in field.get("options", [])]
        if field.get("input_type") == "select":
            # A blank form must keep the image default or the administrator's choice.
            check(field.get("value") in choices and field["value"] in ("default", setting.get("default")), "Invalid value")
        else:
            check("pattern" not in setting or field.get("validator_regex_description"), "Missing validator_regex_description")
        listed = "values" in setting and not {"pattern", "file"} & setting.keys()
        for option in choices + [option["value"] for option in page.get("options", [])]:
            check(not listed or option in [*setting["values"], "default", "form"], f"The image rejects {option}")
        check(("switch" in page or "form" in [option["value"] for option in page.get("options", [])]) == ("switch" in setting),
              "A setting with a switch needs one on the page, and only then")
    return form


def pick_form(feature):
    """Describe the choice to install a feature at session start. Its text comes from feature.json."""
    label, help = f"Install {feature['name']}", feature["description"]
    return {
        "form": {"label": label, "value": "false", "input_type": "select", "help": f"{help} Ready shortly after the desktop opens.",
                 "options": [{"value": "false", "label": "No"}, {"value": "true", "label": "Yes"}]},
        "page": {"label": label, "help": f"{help} Each session downloads it, so the server needs internet access.",
                 "options": [{"value": "false", "label": "Disabled"}, {"value": "true", "label": "Enabled for everyone"},
                             {"value": "form", "label": "Let users choose"}]},
    }


def with_shells(options, shells):
    # The shells of the image follow the first choice, which keeps the default.
    return [*options[:1], *shells, *options[1:]]


def image_settings(root, features):
    """Return the launch form fields and the New page fields of an image, and the features it has or can install."""
    settings = merge_settings(root, features)
    base = root / BASE
    entries = list(load_form(base, check_settings(read_json(base / "settings.json"), base / "settings.json")).items())
    shells = []
    for name in features:
        feature = load_feature(root, name)
        if "shell" in feature:
            shells.append({"label": feature["name"], "value": feature["shell"]})
        for key, entry in load_form(root / FOLDER / name, feature["settings"]).items():
            keys = [item for item, _ in entries]
            if "after" in entry and entry["after"] not in keys:
                raise ValueError(f"{key} of {name} follows {entry['after']}, which this image does not have")
            entries.insert(keys.index(entry["after"]) + 1 if "after" in entry else len(entries), (key, entry))

    picks = {}
    for name in on_demand_features(root, features):
        key, _ = on_demand_setting(name)
        picks[key] = name
        entries.append((key, pick_form(load_feature(root, name))))

    form, page, switches, on_demand = [], [], {}, {}
    for key, entry in entries:
        setting = settings[key]
        field = {"key": key, **FIELD, **entry["form"]}
        field["options"] = [{"label": option["label"], "value": option["value"]} for option in field["options"]]
        defaults = {**field, **entry["page"]}
        if key == "CODEUP_SHELL":
            field["options"] = with_shells(field["options"], shells)
            defaults["options"] = with_shells(defaults["options"], shells)
        if "pattern" in setting:
            for item in (field, defaults):
                if item["input_type"] != "select":
                    item["validator_regex"] = f"^({setting['pattern']})?$"
        # A catalog entry names the features that its form offers.
        if key in picks:
            on_demand[picks[key]] = field
        # Bash alone is not a choice.
        elif field["input_type"] != "select" or len([o for o in field["options"] if o["value"] != "default"]) > 1:
            form.append(field)
        switch = defaults.pop("switch", None)
        page.append({name: defaults[name] for name in (
            "key", "label", "help", "input_type", "options", "validator_regex", "validator_regex_description")})
        if "switch" in setting:
            switches[key] = setting["switch"]
        if switch:
            page.append({"key": setting["switch"], "asks": key, "input_type": "select", **switch, "options": [
                {"value": "true", "label": "Let users choose"}, {"value": "false", "label": "Disabled"}]})
    return {"form": form, "page": page, "switches": switches, "on_demand": on_demand, "installed": features}


def all_settings(root):
    result = {}
    for row, _ in discover_images(root):
        if row["target"] == "standalone":
            continue
        inherited, _ = resolve_features(root, "core", row["core"])
        added = row.get("features", []) if row["target"] == "workspace" else []
        result[row["image"]] = image_settings(root, session_features(root, inherited + added))
    # Features without an image never reach a catalog, so check them here.
    for path in sorted((root / FOLDER).glob("*/feature.json")):
        load_form(path.parent, load_feature(root, path.parent.name)["settings"])
    return result


if __name__ == "__main__":
    print(json.dumps(all_settings(ROOT)))
