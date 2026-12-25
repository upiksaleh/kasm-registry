#!/bin/bash
# Run each feature's session.sh as the desktop user after XFCE starts. A slow or failing script
# cannot hold up the desktop. The scripts run one at a time, so a feature can rely on the ones before it.
session=/opt/codeup-kasm/session
[[ $EUID != 0 ]] || exit 0

# XFCE can restart during a session. One run at a time is enough.
exec 9>/tmp/.codeup-session.lock
flock -n 9 || exit 0

while read -r feature; do
    [[ ! -e $session/$feature/session.sh ]] ||
        "$session/$feature/session.sh" </dev/null 9>&- || echo "codeup-session: The $feature script failed." >&2
done < "$session/features.txt"
