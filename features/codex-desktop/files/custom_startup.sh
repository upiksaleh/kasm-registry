#!/bin/bash
# Kasm runs this in the session as the desktop user. Keep one Codex Desktop open, like Kasm's images with one app.
state=/run/codeup-codex
# Kasm also calls this script with arguments to open a link, which this app has no use for.
(($# == 0)) || exit 0
if [[ -n ${DISABLE_CUSTOM_STARTUP:-} ]]; then exec sleep infinity; fi
/usr/bin/filter_ready
/usr/bin/desktop_ready

installed() { [[ -e $state/ready || ! -e $state ]] && [[ -x /usr/bin/chatgpt ]]; }
until installed; do
    while [[ -e $state/retry/now ]]; do sleep 0.2; done
    until installed || [[ -e $state/failed ]]; do sleep 1; done |
        zenity --progress --pulsate --auto-close --no-cancel --title "Codex Desktop" --width 420 \
            --text "Downloading Codex Desktop from OpenAI. It opens by itself in a few minutes." 2>/dev/null
    if [[ -e $state/failed ]]; then
        zenity --error --title "Codex Desktop" --width 420 --ok-label "Try again" \
            --text "Codex Desktop could not be installed. Check the internet connection of this session. The log is in $state/install.log." 2>/dev/null
        touch "$state/retry/now"
    fi
    sleep 1
done

# The app can store secrets in the desktop's keyring. A new one asks for a password that the user would need in every
# session, so give it an empty one. It protects its content no better than any other file in the home folder.
printf '\n' | gnome-keyring-daemon --unlock --components=secrets &> /dev/null

# Print the windows of a program, without its dialogs and small helper windows.
windows() {
    local window pid properties
    while read -r window _ pid _; do
        [[ $(cat "/proc/$pid/comm" 2>/dev/null) == "$1" ]] || continue
        properties=$(xprop -id "$window" _NET_WM_WINDOW_TYPE WM_TRANSIENT_FOR 2>/dev/null)
        [[ $properties != *WINDOW_TYPE_NORMAL* || $properties == *"window id"* ]] || echo "$window"
    done < <(wmctrl -lp 2>/dev/null)
}

declare -A seen=()
wait=0
while true; do
    app=$(windows ChatGPT)
    # The browser covers the screen too, as there is no panel to find a window behind another one.
    for window in $app $(windows firefox); do
        [[ -z ${seen[$window]:-} ]] || continue
        seen[$window]=true
        wmctrl -i -r "$window" -b add,maximized_vert,maximized_horz
    done
    # Open the app again when the user has closed it. It can also keep running without a window. Starting it then only
    # brings the window back.
    if [[ -n $app ]]; then
        wait=2
    elif ((wait-- <= 0)); then
        setsid /usr/local/bin/chatgpt &> /tmp/codex-desktop.log &
        wait=60
    fi
    sleep 1
done
