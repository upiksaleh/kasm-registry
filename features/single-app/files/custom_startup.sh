#!/bin/bash
# Kasm runs this in the session as the desktop user. Keep the app of this image open, like Kasm's images with one app.
. /opt/codeup-kasm/app.conf
state=/run/codeup-app
# Kasm also calls this script with arguments to open a link, which this app has no use for.
(($# == 0)) || exit 0
if [[ -n ${DISABLE_CUSTOM_STARTUP:-} ]]; then exec sleep infinity; fi
/usr/bin/filter_ready
/usr/bin/desktop_ready

installed() { [[ -e $state/ready || ! -e $state ]] && [[ -x /usr/bin/$command ]]; }
until installed; do
    while [[ -e $state/retry/now ]]; do sleep 0.2; done
    until installed || [[ -e $state/failed ]]; do sleep 1; done |
        zenity --progress --pulsate --auto-close --no-cancel --title "$name" --width 420 \
            --text "Downloading $name from $maker. It opens by itself in a few minutes." 2>/dev/null
    if [[ -e $state/failed ]]; then
        zenity --error --title "$name" --width 420 --ok-label "Try again" \
            --text "$name could not be installed. Check the internet connection of this session. The log is in $state/install.log." 2>/dev/null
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

wait=0
while true; do
    app=$(windows "$process")
    # Every window fills the screen, as there is no panel to find one behind another. The app sets a size of its own again
    # when it changes to another view, such as the one for signing in, so look each time.
    for window in $app $(windows firefox); do
        [[ $(xprop -id "$window" _NET_WM_STATE 2>/dev/null) == *MAXIMIZED_VERT* ]] ||
            wmctrl -i -r "$window" -b add,maximized_vert,maximized_horz
    done
    # Only the keyboard would bring a minimized app back, so do it when nothing but the desktop is left on the screen.
    active=$(xprop -root _NET_ACTIVE_WINDOW 2>/dev/null | grep -o '0x[0-9a-f]*' | head -n 1)
    if [[ -n $app ]] && [[ ${active:-0x0} == 0x0 || $(xprop -id "$active" _NET_WM_WINDOW_TYPE 2>/dev/null) == *TYPE_DESKTOP* ]]; then
        wmctrl -i -a "${app%%$'\n'*}"
    fi
    # Open the app again when the user has closed it. It can also keep running without a window. Starting it then only
    # brings the window back.
    if [[ -n $app ]]; then
        wait=2
    else
        # A start that met the app while it was closing ends without a window, so do not wait the whole minute.
        if ((wait > 3)) && ! kill -0 "$started" 2>/dev/null; then wait=3; fi
        if ((wait-- <= 0)); then
            setsid "/usr/local/bin/$command" &> "/tmp/$command.log" &
            started=$!
            wait=60
        fi
    fi
    sleep 1
done
