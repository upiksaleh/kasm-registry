#!/bin/bash
# Start the complete desktop under a new username and open the terminal through its shortcut.
container=$(docker run -d --shm-size=512m -e VNC_PW="$(openssl rand -hex 16)" -e CODEUP_USERNAME=test-user "$image")
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker exec -i --user 1000 "$container" timeout 120 bash -eu <<'CHECK'
desktop_ready
[[ $(whoami) == test-user ]]
until pgrep -x kwin_x11 >/dev/null && pgrep -x plasmashell >/dev/null; do sleep 0.5; done
until [[ -e /tmp/.codeup-session.lock ]]; do sleep 0.5; done
# Nobody could unlock the screen, because the user has no password.
[[ $(kreadconfig5 --file kscreenlockerrc --group Daemon --key Autolock) == false ]]

export DISPLAY=:1 $(tr '\0' '\n' < "/proc/$(pgrep -x plasmashell)/environ" | grep '^DBUS_SESSION_BUS_ADDRESS=')
# Kasm's notify-send shows a window of kdialog. The messages of our scripts must be in it.
CODEUP_DOTFILES=https://localhost:9/dotfiles /opt/codeup-kasm/session/dotfiles/session.sh >/dev/null || true
until pgrep -fa 'kdialog --passivepopup' | grep -q 'could not be downloaded.*--title Dotfiles'; do sleep 0.2; done
component=/component/io_elementary_terminal_desktop
until qdbus org.kde.kglobalaccel "$component" org.kde.kglobalaccel.Component.shortcutNames 2>/dev/null | grep -Fxq _launch; do sleep 0.5; done
grep -Fxq '_launch=Ctrl+Alt+T,none,Terminal' ~/.config/kglobalshortcutsrc
qdbus org.kde.kglobalaccel "$component" org.kde.kglobalaccel.Component.invokeShortcut _launch
# Kasm's profile also opens a tab in another folder.
until for shell in $(pgrep -P "$(pgrep -fx '(/usr/bin/)?io.elementary.terminal' | head -n 1)" -x bash 2>/dev/null); do
    readlink "/proc/$shell/cwd"
done | grep -Fxq "$HOME"; do sleep 0.5; done
CHECK
