#!/bin/bash
profile -e CODEUP_USERNAME=test-user <<'CHECK'
for program in startplasma-x11 kwin_x11 dolphin konsole kate systemsettings; do command -v "$program"; done
[[ -d /run/user/1000 && -O /run/user/1000 ]]
CHECK

# The complete session has Plasma, and nothing of XFCE runs next to it.
container=$(docker run -d --shm-size=512m -e VNC_PW="$(openssl rand -hex 16)" -e CODEUP_USERNAME=test-user "$image")
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker exec -i --user 1000 "$container" timeout 120 bash -eu <<'CHECK'
desktop_ready
[[ $(whoami) == test-user ]]
until pgrep -x kwin_x11 >/dev/null && pgrep -x plasmashell >/dev/null; do sleep 0.5; done
until [[ -e /tmp/.codeup-session.lock ]]; do sleep 0.5; done
if pgrep 'xfce4-|xfwm4|xfdesktop|light-locker'; then exit 1; fi
# Nobody could unlock the screen, because the user has no password.
[[ $(kreadconfig6 --file kscreenlockerrc --group Daemon --key Autolock) == false ]]
CHECK
