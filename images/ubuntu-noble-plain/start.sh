#!/bin/bash
# Start KasmVNC and XFCE. Kasm logs in over HTTPS on port 6901 as kasm_user with the password in VNC_PW.
set -euo pipefail
password=${VNC_PW:?Set VNC_PW to the password of kasm_user}
unset VNC_PW

# A new persistent profile is an empty folder.
[[ -e ~/.bashrc ]] || cp -rT /etc/skel ~
mkdir -p ~/.vnc
openssl req -x509 -nodes -newkey rsa:2048 -days 3650 -subj /CN=kasm -keyout ~/.vnc/self.pem -out ~/.vnc/self.pem 2>/dev/null
# Kasm's own images have these two users. The second one can only watch.
rm -f ~/.kasmpasswd
printf '%s\n%s\n' "$password" "$password" | kasmvncpasswd -u kasm_user -wo >/dev/null
printf '%s\n%s\n' "$password" "$password" | kasmvncpasswd -u kasm_viewer -r >/dev/null

# Kasm restarts a container that stops. The old lock of the display is still there then.
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
kasmvncserver :1 -select-de manual -noxstartup

# Bash stays the first process to stop at once and to clean up after closed programs.
trap exit TERM
export DISPLAY=:1
# Without this the screen turns black after ten minutes.
xset s off
startxfce4 &
wait $!
