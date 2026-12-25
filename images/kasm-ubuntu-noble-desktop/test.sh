#!/bin/bash
# Check that Kasm's own programs still work next to ours, under a new username.
set -euo pipefail
image=${1:?Pass the image to test}
source "$(dirname "$0")/../../common/tests/helpers.sh"

profile -e CODEUP_USERNAME=dev <<'CHECK'
[[ $(ls ~/Desktop/*.desktop | wc -l) -ge 5 ]]
for shortcut in ~/Desktop/*.desktop; do
    [[ -O $shortcut && -x $shortcut ]]
    program=$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' "$shortcut" | head -n 1)
    command -v "$program" || { echo "$shortcut starts a missing program" >&2; exit 1; }
done
for program in code firefox thunderbird ansible; do command -v "$program"; done
CHECK

# Open one of them in a complete session.
container=$(docker run -d --shm-size=512m -e VNC_PW="$(openssl rand -hex 16)" -e CODEUP_USERNAME=dev "$image")
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker exec -i --user 1000 "$container" timeout 120 bash -eu <<'CHECK'
# The account is renamed while the container starts, so wait for the desktop first.
desktop_ready
[[ $(whoami) == dev ]]
export DISPLAY=:1
firefox about:blank &>/dev/null &
until wmctrl -l 2>/dev/null | grep -q 'Mozilla Firefox'; do sleep 0.5; done
CHECK
echo "$image programs checks passed."
