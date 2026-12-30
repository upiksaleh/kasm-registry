#!/bin/bash
# Start the desktop like Kasm does and check it from inside the container. Usage: test.sh <image>
set -euo pipefail
image=${1:?Pass the image to test}
VNC_PW=$(openssl rand -hex 16)
export VNC_PW

# A new persistent profile is an empty folder of the desktop user.
container=$(docker run -d --shm-size=512m --tmpfs /home/kasm-user:uid=1000,gid=1000 -e VNC_PW "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT

check() {
    docker exec -i "$container" timeout 60 bash -eu <<'CHECK'
until pgrep -x xfdesktop >/dev/null; do sleep 0.5; done
mapfile -d '' -t environment < "/proc/$(pgrep -x xfdesktop)/environ"
# Nothing runs as root, and programs on the desktop cannot read the password.
[[ $(ps -eo uid= | sort -u | tr -d ' ') == 1000 ]]
[[ "${environment[*]}" != *VNC_PW* ]]
status() { curl -ksS --max-time 10 --retry 3 --retry-connrefused -o /dev/null -w '%{http_code}' "$@"; }
[[ $(status https://127.0.0.1:6901/) == 401 ]]
[[ $(status -u "kasm_user:$VNC_PW" https://127.0.0.1:6901/) == 200 ]]
[[ $(xset -display :1 q) == *'timeout:  0 '* ]]
[[ -e ~/.bashrc ]]
env -i "${environment[@]}" xfce4-terminal &
until pgrep -x xfce4-terminal >/dev/null; do sleep 0.2; done
CHECK
}

check
# Kasm restarts a container that stops, for example when the user logs out.
docker kill "$container" >/dev/null
docker start "$container" >/dev/null
check
echo "$image desktop smoke test passed."
