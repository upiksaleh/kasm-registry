"""Check the session settings and print them as NUL-separated keys, values and sources.

The rules come from the image's features. Values in the environment belong to the workspace
administrator. The launch form answers come from the user, so they are untrusted input.
"""
import json
import os
import re
import sys
import time

MAX_FILE = 65536
# An RSA key of 4096 bits has about 750.
MAX_VALUE = 1024


def warn(message):
    print(f"codeup-init: {message}", file=sys.stderr)


def problem(setting, value, installs=()):
    """Return why a value breaks the setting's rules, or None. The session can still install what is in installs."""
    values = setting.get("values", [])
    if value in values or value in installs:
        return None
    if "pattern" in setting and not re.fullmatch(setting["pattern"], value, re.ASCII):
        return "has an unsupported format."
    if "file" in setting:
        if "/" in value or not os.path.isfile(setting["file"].replace("{value}", value)):
            return "is not available in this image."
    elif values:
        return f"must be {' or '.join(values)}."
    return None


def read_answers(path):
    with open(path, "rb") as file:
        content = file.read(MAX_FILE + 1)
    if len(content) > MAX_FILE:
        raise ValueError("file is too large")
    answers = json.loads(content.decode("utf-8-sig"))
    if not isinstance(answers, dict):
        raise ValueError("expected a JSON object")
    return answers


def wait_for_answers(path, wait):
    # The file can be missing or half-written while Kasm is still copying it.
    deadline = time.monotonic() + wait
    while True:
        try:
            return read_answers(path)
        except (OSError, ValueError, RecursionError) as error:
            if time.monotonic() >= deadline:
                missing = isinstance(error, FileNotFoundError)
                if wait or not missing:
                    reason = "file not found" if missing else "file is not readable JSON"
                    warn(f"Launch form skipped, {reason}. Using the workspace settings.")
                return {}
            time.sleep(0.1)


def emit(key, value, source):
    sys.stdout.buffer.write(os.fsencode(f"{key}\0{value}\0{source}\0"))


def installable(setting, allowed):
    """List the values that the workspace lets a session install, such as a shell that the image does not have."""
    return [value for value, key in setting.get("installs", {}).items() if allowed(key)]


def enabled(key):
    return os.environ.get(key) == "true"


def workspace_values(settings):
    """Print the administrator's values. A setting with a default always gets a valid one."""
    for key, setting in settings.items():
        value = os.environ.get(key, "")
        reason = value and problem(setting, value, installable(setting, enabled))
        if reason:
            warn(f"{key} {reason}")
            if "default" in setting:
                sys.exit(1)
            value = ""
        emit(key, value or setting.get("default", ""), "workspace")


def closed_settings(settings):
    """Return the settings that the administrator has not opened to users."""
    closed = set()
    for key, setting in settings.items():
        switch = setting.get("switch")
        value = switch and (os.environ.get(switch) or "false")
        if value not in (None, "true", "false"):
            warn(f"{switch} must be true or false.")
            sys.exit(1)
        if value == "false":
            closed.add(key)
    return closed


def form_values(settings, answers, closed):
    for key, setting in settings.items():
        value = answers.get(key)
        if value is None:
            continue
        if not isinstance(value, str) or len(value) > MAX_VALUE or not value.strip().isprintable():
            reason = "is not a short line of text."
        else:
            value = value.strip()
            # "default" is the first choice of a dropdown.
            if not value or (value == "default" and {"values", "file"} & setting.keys()):
                continue
            installs = installable(setting, lambda install: enabled(install) or install not in closed)
            reason = "is not open to users in this workspace." if key in closed else problem(setting, value, installs)
        if reason:
            warn(f"Ignored a launch form answer. {key} {reason}")
        else:
            emit(key, value, "form")


def main(rules, path, wait):
    with open(rules, encoding="utf-8") as file:
        settings = json.load(file)
    workspace_values(settings)
    closed = closed_settings(settings)
    form_values(settings, wait_for_answers(path, wait), closed)


main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
