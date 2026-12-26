#!/bin/bash
# The permissions of workspaces/ubuntu-resolute-gnome.
allowed=(--security-opt writable-cgroups=true --tmpfs /run)
start() {
    container=$(docker run -d --shm-size=512m -e VNC_PW="$(openssl rand -hex 16)" "$@" "$image")
    containers+=("$container")
}
inside() { docker exec -i --user "$1" "$container" timeout 120 bash -eu; }
containers=()
trap 'docker rm -f "${containers[@]}" >/dev/null; rm -rf "$work"' EXIT

printf '%s' '{"CODEUP_USERNAME": "test-user", "CODEUP_SUDO": "true"}' > "$work/form.json"
start "${allowed[@]}" --memory 3g -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" -e CODEUP_FORM_SUDO=true \
    -e TZ=Asia/Makassar -e CODEUP_GIT_NAME='Dev "$(id)" \User'
session='
export XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
desktop_ready
until systemctl --user is-active -q gnome-session.target && [[ -e /tmp/.codeup-session.lock ]]; do sleep 0.5; done'
inside 1000 <<CHECK
$session
[[ \$(ps -p 1 -o comm=) == systemd && \$(whoami) == test-user ]]
state=\$(systemctl is-system-running --wait) || { systemctl --failed --no-legend; exit 1; }
[[ \$state == running ]]
# systemd does not start the SSH server of Ubuntu's package, which runs as root.
if pgrep sshd || (: < /dev/tcp/127.0.0.1/22) 2>/dev/null || systemctl list-sockets --all | grep ssh; then exit 1; fi
if pgrep 'xfce4-|xfdesktop'; then exit 1; fi

# The programs get the settings of the session, but never its password.
systemd-run --user -q --wait --pipe env > /tmp/environment
grep -Fx CODEUP_USERNAME=test-user /tmp/environment
grep -Fx TZ=Asia/Makassar /tmp/environment
grep -Fx 'CODEUP_GIT_NAME=Dev "\$(id)" \\User' /tmp/environment
grep -Fx PULSE_SERVER=unix:/run/pulse/native /tmp/environment
if grep VNC_PW /tmp/environment || [[ -r /run/codeup-gnome/kasm.env ]]; then exit 1; fi
[[ \$(sudo -n id -u) == 0 ]]

# The viewer fills the display, also in another size.
export DISPLAY=:1 XAUTHORITY=\$HOME/.Xauthority
for size in 1280x800 1920x1080; do
    xrandr -s \$size
    until [[ \$(wmctrl -lG | awk '{print \$3, \$4, \$5 "x" \$6}') == "0 0 \$size" ]]; do sleep 0.5; done
done
CHECK

# The browser draws the mouse pointer. It needs a real one from the X server, with the shape that GNOME chose.
cat > "$work/pointer.py" <<'PYTHON'
import ctypes
import time


class Cursor(ctypes.Structure):
    _fields_ = [("place", ctypes.c_short * 2), ("size", ctypes.c_ushort * 2), ("hotspot", ctypes.c_ushort * 2),
                ("serial", ctypes.c_ulong), ("pixels", ctypes.POINTER(ctypes.c_ulong))]


x11, fixes, xtest = (ctypes.CDLL(name) for name in ("libX11.so.6", "libXfixes.so.3", "libXtst.so.6"))
x11.XOpenDisplay.restype = ctypes.c_void_p
fixes.XFixesGetCursorImage.restype = ctypes.POINTER(Cursor)
display = ctypes.c_void_p(x11.XOpenDisplay(None))
for step in range(200):
    xtest.XTestFakeMotionEvent(display, -1, 600 + step, 400, 0)
    x11.XSync(display, 0)
    time.sleep(0.1)
    cursor = fixes.XFixesGetCursorImage(display).contents
    if any(cursor.pixels[i] >> 24 & 255 for i in range(cursor.size[0] * cursor.size[1])):
        break
else:
    raise SystemExit("GNOME shows no pointer to the browser")
PYTHON
docker exec -i --user 1000 -e DISPLAY=:1 "$container" bash -c 'XAUTHORITY=$HOME/.Xauthority python3 -' < "$work/pointer.py"
docker logs "$container" > "$work/log" 2>&1
grep -q 'KasmVNC environment started' "$work/log"

# A user with sudo can group processes, but cannot raise the memory limit of the session.
inside 0 <<'CHECK'
limit=/sys/fs/cgroup/memory.max
[[ -e $limit ]] || exit 0
before=$(<$limit)
[[ $before != max ]]
if echo max > $limit; then exit 1; fi
[[ $(<$limit) == "$before" ]]
CHECK

# Logging out opens a new desktop, and a restarted container works like the first time.
inside 1000 <<CHECK
$session
old=\$(pidof mutter-devkit)
gnome-session-quit --logout --no-prompt
until new=\$(pidof mutter-devkit) && [[ \$new != "\$old" ]]; do sleep 0.5; done
CHECK
docker restart -t 1 "$container" >/dev/null
inside 1000 <<<"$session"

# Without the permissions people get XFCE and the reason.
for options in "" "${allowed[*]:0:2}" "${allowed[*]:2}"; do
    start $options
    inside 1000 <<'CHECK'
desktop_ready
until [[ -e /tmp/.codeup-session.lock ]]; do sleep 0.5; done
pgrep -x xfce4-session
CHECK
    docker logs "$container" 2>&1 | grep 'GNOME cannot run, so XFCE starts'
done
