#!/bin/bash
# Check that Kasm's own programs still work next to ours, under a new username.
set -euo pipefail
image=${1:?Pass the image to test}
source "$(dirname "$0")/../../common/tests/helpers.sh"

profile -e CODEUP_USERNAME=dev <<'CHECK'
# In Kasm's core, the icons in the panel only say that the program is missing.
launchers=$(sed -n 's/^launchers=//p' ~/.config/plasma-org.kde.plasma.desktop-appletsrc)
for launcher in ${launchers//,/ }; do
    program=$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' "/usr/share/applications/${launcher#applications:}" | head -n 1)
    [[ $program != *kdialog ]] && command -v "$program" || { echo "$launcher starts a missing program" >&2; exit 1; }
done
for program in code thunderbird remmina; do command -v "$program"; done
CHECK

# Open the browser in a complete session.
container=$(docker run -d --shm-size=512m -e VNC_PW="$(openssl rand -hex 16)" -e CODEUP_USERNAME=dev "$image")
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker exec -i --user 1000 "$container" timeout 120 bash -eu <<'CHECK'
# The account is renamed while the container starts, so wait for the desktop first.
desktop_ready
[[ $(whoami) == dev ]]
export DISPLAY=:1
"$(sed -n 's/^Exec=\([^ ]*\).*/\1/p' /usr/share/applications/browser.desktop | head -n 1)" about:blank &>/dev/null &
until wmctrl -l 2>/dev/null | grep -Eq 'Chrom(e|ium)'; do sleep 0.5; done
CHECK
echo "$image programs checks passed."
