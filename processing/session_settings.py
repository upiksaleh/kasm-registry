"""Print the session settings of every image in this repository as JSON.

They come from the image's feature list, so the launch form and the New page always match it.
features/README.md describes the fields of feature.json and form.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common"))
from resolve_features import (BASE, FOLDER, check_settings, load_feature, load_images, merge_settings, on_demand_features,
                              on_demand_setting, own_dockerfile, read_json, resolve_features, session_features)

# Kasm's launch form fields and their empty values.
FIELD = {"label": None, "value": None, "input_type": "text", "required": False, "allow_saving": True,
         "placeholder": None, "help": None, "options": [], "validator_regex": None,
         "validator_regex_description": None, "display_if": None}
# The form asks once for each of these groups and shows the tools of a group only to those who want one of them.
GROUPS = {category: group for group in json.loads((ROOT / "site/feature-groups.json").read_text()) if "key" in group
          for category in group["categories"]}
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
        # A setting of a feature that sessions install can share the switch of that choice, which the page has already.
        shared = setting.get("switch") == on_demand_setting(folder.name)[1]["switch"]
        check(("switch" in page or "form" in [option["value"] for option in page.get("options", [])]) == ("switch" in setting and not shared),
              "A setting with a switch needs one on the page, and only then")
    return form


def pick_form(feature, shell):
    """Describe the choice to install a feature at session start. Its text comes from feature.json."""
    label, help = f"Install {feature['name']}", feature["description"]
    asks = help
    if "shell" in feature:
        # Users pick it as their shell, so the form has no field of its own.
        help += " Users pick it under Shell. If everyone gets it, it becomes the default shell."
    elif shell:
        asks += f" Uses {shell} for new terminals, unless you choose Bash as the shell."
        help += f" It comes with {shell}, which becomes the default shell of a session that has it."
    return {
        "form": {"label": label, "value": "false", "input_type": "select", "help": f"{asks} Ready shortly after the desktop opens.",
                 "options": [{"value": "false", "label": "No"}, {"value": "true", "label": "Yes"}]},
        "page": {"label": label, "help": f"{help} Each session downloads it, so the server needs internet access.",
                 "options": [{"value": "false", "label": "Disabled"}, {"value": "true", "label": "Enabled for everyone"},
                             {"value": "form", "label": "Let users choose"}]},
    }


def group_field(group):
    """Ask whether the user wants tools of a group. site/lib/codeup-settings.js adds their names and hides them until then."""
    return {"key": group["key"], **FIELD, "label": group["title"], "value": "none", "input_type": "select",
            "options": [{"label": "None", "value": "none"}, {"label": "Choose tools", "value": "choose"}]}


def with_shells(options, shells):
    # The shells of the image follow the first choice, which keeps the default.
    return [*options[:1], *shells, *options[1:]]


def image_settings(root, features):
    """Return the launch form fields and the New page fields of an image, and the features that sessions can add to it.

    The form has the fields of all these features. site/lib/codeup-settings.js leaves out those that a workspace does not offer.
    """
    settings = merge_settings(root, features)
    owners = {}
    base = root / BASE
    entries = list(load_form(base, check_settings(read_json(base / "settings.json"), base / "settings.json")).items())

    def add(name, feature):
        """Add the settings of a feature. Most follow at the end."""
        keys = []
        for key, entry in load_form(root / FOLDER / name, feature["settings"]).items():
            order = [item for item, _ in entries]
            if "after" in entry and entry["after"] not in order:
                raise ValueError(f"{key} of {name} follows {entry['after']}, which this image does not have")
            entries.insert(order.index(entry["after"]) + 1 if "after" in entry else len(entries), (key, entry))
            keys.append(key)
            owners[key] = name
        return keys

    shells, picks, installs, in_shell_field, without_default = [], {}, [], set(), set()
    offered = [(feature, load_feature(root, feature.name)) for feature in on_demand_features(root, features)]
    order = list(GROUPS)
    # Tools follow the order of their groups. Those without a group come first.
    offered.sort(key=lambda item: order.index(item[1]["category"]) if item[1]["category"] in GROUPS else -1)
    for name in features:
        feature = load_feature(root, name)
        if "shell" in feature:
            shells.append({"label": feature["name"], "value": feature["shell"]})
        add(name, feature)
    for (name, label, _, shell), feature in offered:
        key, _ = on_demand_setting(name)
        owners[key] = name
        picks[name] = {"key": key, "fields": []}
        if "opt_in" in feature:
            picks[name]["opt_in"] = True
        without_default.update(field for field, setting in feature["settings"].items() if "file" in setting)
        if "shell" in feature:
            shells.append({"label": label, "value": name})
            in_shell_field.add(key)
        if shell:
            picks[name]["shell"] = shell
        elif feature["category"] in GROUPS:
            picks[name]["group"] = GROUPS[feature["category"]]["key"]
        entry = key, pick_form(feature, next((item["label"] for item in shells if item["value"] == shell), None))
        (installs if shell else entries).append(entry)
        # What to install follows the choice to install it.
        picks[name]["fields"] += add(name, feature)
    # What brings a shell belongs next to it.
    place = [key for key, _ in entries].index("CODEUP_SHELL") + 1
    entries[place:place] = installs

    # The page shows what the image does when the workspace sets nothing. "auto" picks the first shell of the image.
    defaults_of = {key: setting.get("default") for key, setting in settings.items()}
    if defaults_of["CODEUP_SHELL"] == "auto":
        defaults_of["CODEUP_SHELL"] = next((item["value"] for item in shells if item["value"] not in picks), "bash")

    # The question of a group comes before its first tool.
    first = {}
    for pick in picks.values():
        first.setdefault(pick.get("group"), pick["key"])
    groups = {first[group["key"]]: group for group in GROUPS.values() if group["key"] in first}
    form, page, switches = [], [], {}
    for key, entry in entries:
        if key in groups:
            form.append(group_field(groups[key]))
        setting = settings[key]
        field = {"key": key, **FIELD, **entry["form"]}
        field["options"] = [{"label": option["label"], "value": option["value"]} for option in field["options"]]
        defaults = {**field, **entry["page"]}
        if key == "CODEUP_SHELL":
            field["options"] = with_shells(field["options"], shells)
            # Administrators set a default from the image. Installing a shell for everyone makes it the default.
            defaults["options"] = with_shells(defaults["options"], [item for item in shells if item["value"] not in picks])
        elif key in without_default and field["input_type"] == "select":
            # The session cannot check the file yet, so it would take "default" for the name of one. Send the real name.
            field["options"] = [option for option in field["options"] if option["value"] != "default"]
            field["value"] = setting["default"]
        if "pattern" in setting:
            for item in (field, defaults):
                if item["input_type"] != "select":
                    item["validator_regex"] = f"^({setting['pattern']})?$"
        if key not in in_shell_field:
            form.append(field)
        switch = defaults.pop("switch", None)
        about = {"default": defaults_of[key], "feature": owners.get(key)}
        page.append({**{name: defaults[name] for name in (
            "key", "label", "help", "input_type", "options", "validator_regex", "validator_regex_description")}, **about})
        if "switch" in setting:
            switches[key] = setting["switch"]
        if switch:
            page.append({"key": setting["switch"], "asks": key, "input_type": "select", **switch, "options": [
                {"value": "true", "label": "Let users choose"}, {"value": "false", "label": "Disabled"}],
                **about, "default": "false"})
    return {"form": form, "page": page, "switches": switches, "picks": picks, "installed": features}


def all_settings(root):
    result = {}
    for name in load_images(root):
        if own_dockerfile(root, name):
            continue
        inherited, added = resolve_features(root, name)
        result[name] = image_settings(root, session_features(root, inherited + added))
    # Features without an image never reach a catalog, so check them here.
    for path in sorted((root / FOLDER).glob("*/feature.json")):
        load_form(path.parent, load_feature(root, path.parent.name)["settings"])
    return result


if __name__ == "__main__":
    print(json.dumps(all_settings(ROOT)))
