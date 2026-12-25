#!/bin/bash
# Start the complete desktop and check it from inside the container. Usage: desktop.sh <image>
set -euo pipefail
image=${1:?Pass the image to test}
VNC_PW=$(openssl rand -hex 16)
export VNC_PW

# Kasm waits for a non-loopback interface. Keep all ports inside Docker.
# The dotfiles address does not answer. The desktop must start anyway.
container=$(docker run -d --shm-size=512m -e VNC_PW -e CODEUP_DOTFILES=https://localhost:9/dotfiles "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT

docker exec -i --user 1000 "$container" timeout 90 bash -eu <<'CHECK'
desktop_ready
grep -Eq '^Uid:[[:space:]]+1000[[:space:]]+1000[[:space:]]' /proc/1/status
grep -Eq '^Gid:[[:space:]]+1000[[:space:]]+1000[[:space:]]' /proc/1/status
grep -Eq '^CapEff:[[:space:]]+0+$' /proc/1/status
pgrep -u 1000 -x xfce4-session >/dev/null
status=$(curl -ksS --max-time 10 --retry 3 --retry-connrefused \
    -u "kasm_user:$VNC_PW" -o /dev/null -w '%{http_code}' https://127.0.0.1:6901/)
echo "KasmVNC HTTP $status"
[[ $status == 200 ]]
until grep -qs 'could not be downloaded' ~/.dotfiles.log; do sleep 0.5; done
[[ -O ~/.dotfiles.log && ! -e ~/.dotfiles ]]
CHECK
echo "$image desktop smoke test passed."
