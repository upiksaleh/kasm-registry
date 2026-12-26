#!/bin/bash
# Run each feature's session.sh as the desktop user after XFCE starts. A slow or failing script
# cannot hold up the desktop. The scripts run one at a time, so a feature can rely on the ones before it.
session=/opt/codeup-kasm/session
[[ $EUID != 0 ]] || exit 0

# XFCE can restart during a session. One run at a time is enough.
exec 9>/tmp/.codeup-session.lock
flock -n 9 || exit 0

run_script() {
    [[ ! -e $1/session.sh ]] || "$1/session.sh" </dev/null 9>&- || echo "codeup-session: The ${1##*/} script failed." >&2
}

# install-features.sh starts now, if the session has picks. Wait for it, so dotfiles can use the tools.
picks=/var/lib/codeup-features
if [[ -e $picks/lock ]] && flock -s -w 330 "$picks/lock" true; then
    for pick in "$picks"/*.done; do
        pick=${pick##*/}
        run_script "$session/on_demand/${pick%.done}"
    done
    if [[ -s $picks/message ]] && ! cmp -s "$picks/message" /tmp/.codeup-features-shown; then
        cp "$picks/message" /tmp/.codeup-features-shown
        icon=dialog-information
        [[ $(< "$picks/message") != Not* ]] || icon=dialog-error
        # The options go last, because the notify-send in KasmOS takes everything after -i for the icon.
        timeout 5 notify-send "Session tools" "$(< "$picks/message")" -i "$icon" 2>/dev/null || true
    fi
fi 9>&-

while read -r feature; do
    run_script "$session/$feature"
done < "$session/features.txt"
