"""Print supported Kasm launch form answers as NUL-separated keys and values."""
import json
import sys
import time

# Every other variable stays with the workspace administrator. The initializer checks each answer.
KEYS = (
    "CODEUP_USERNAME", "CODEUP_SHELL", "CODEUP_OMZ_THEME", "CODEUP_GIT_NAME", "CODEUP_GIT_EMAIL",
    "CODEUP_DOTFILES", "CODEUP_SUDO",
)
SELECTS = ("CODEUP_SHELL", "CODEUP_OMZ_THEME", "CODEUP_SUDO")
MAX_FILE = 65536
MAX_VALUE = 256


def warn(message):
    print(f"codeup-init: {message}", file=sys.stderr)


def read_answers(path):
    with open(path, "rb") as file:
        content = file.read(MAX_FILE + 1)
    if len(content) > MAX_FILE:
        raise ValueError("file is too large")
    answers = json.loads(content.decode("utf-8-sig"))
    if not isinstance(answers, dict):
        raise ValueError("expected a JSON object")
    return answers


def main(path, wait):
    # The file can be missing or half-written while Kasm is still copying it.
    deadline = time.monotonic() + wait
    while True:
        try:
            answers = read_answers(path)
            break
        except (OSError, ValueError, RecursionError) as error:
            if time.monotonic() >= deadline:
                reason = "file not found" if isinstance(error, FileNotFoundError) else "file is not readable JSON"
                warn(f"Launch form skipped, {reason}. Using the workspace settings.")
                return
            time.sleep(0.1)

    for key in KEYS:
        value = answers.get(key)
        if value is None:
            continue
        if not isinstance(value, str) or len(value) > MAX_VALUE or not value.strip().isprintable():
            warn(f"Ignored the launch form value for {key}.")
            continue
        value = value.strip()
        if value and not (key in SELECTS and value == "default"):
            sys.stdout.buffer.write(f"{key}\0{value}\0".encode())


main(sys.argv[1], int(sys.argv[2]))
