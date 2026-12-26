#!/bin/bash
# Start the complete desktop and check it from inside the container. Usage: desktop.sh <image>
set -euo pipefail
image=${1:?Pass the image to test}
VNC_PW=$(openssl rand -hex 16)
export VNC_PW

# The processes of the desktop user must have no privileges. In GNOME systemd is the first process instead of Kasm's script.
features=$(docker run --rm --entrypoint cat "$image" /opt/codeup-kasm/session/features.txt)
options=() desktop=xfce4-session terminal=xfce4-terminal unprivileged=1
if grep -Fxq plasma <<< "$features"; then desktop=plasmashell terminal=konsole; fi
if grep -Fxq kasmos <<< "$features"; then desktop=plasmashell terminal=io.elementary.terminal; fi
if grep -Fxq gnome <<< "$features"; then
    desktop=gnome-shell terminal=ptyxis unprivileged=
    options=(--security-opt writable-cgroups=true --tmpfs /run)
fi

# Kasm waits for a non-loopback interface. Keep all ports inside Docker.
# The dotfiles address does not answer. The desktop must start anyway.
# Sessions of an image without Zsh install it.
container=$(docker run -d --shm-size=512m -e VNC_PW -e CODEUP_DOTFILES=https://localhost:9/dotfiles \
    -e CODEUP_INSTALL_ZSH=true -e CODEUP_SHELL=zsh ${options[@]+"${options[@]}"} "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT

docker exec -i --user 1000 -e desktop=$desktop -e terminal=$terminal -e unprivileged=$unprivileged "$container" timeout 90 bash -eu <<'CHECK'
desktop_ready
# In KasmOS this command only waits for the first process of Plasma.
until pgrep -u 1000 -x "$desktop" >/dev/null; do sleep 0.5; done
# The oldest one is the desktop itself. It briefly has copies while it starts programs.
for pid in ${unprivileged:+1} $(pgrep -u 1000 -ox "$desktop"); do
    grep -Eq '^Uid:[[:space:]]+1000[[:space:]]+1000[[:space:]]' /proc/$pid/status
    grep -Eq '^Gid:[[:space:]]+1000[[:space:]]+1000[[:space:]]' /proc/$pid/status
    grep -Eq '^CapEff:[[:space:]]+0+$' /proc/$pid/status
done
# A terminal has Zsh, also one that opens before Zsh is installed.
if [[ $desktop == gnome-shell ]]; then
    export XDG_RUNTIME_DIR=/run/user/1000
    until systemctl --user is-active -q gnome-session.target; do sleep 0.5; done
    systemd-run --user -q "$terminal"
else
    mapfile -d '' -t environment < "/proc/$(pgrep -u 1000 -ox "$desktop")/environ"
    env -i "${environment[@]}" setsid "$terminal" &> /tmp/terminal.log &
fi
until pgrep -u 1000 -x zsh >/dev/null; do sleep 0.2; done
until [[ -e ~/.zshrc ]]; do sleep 0.2; done
[[ $(getent passwd 1000) == *:/usr/bin/zsh ]]
status=$(curl -ksS --max-time 10 --retry 3 --retry-connrefused \
    -u "kasm_user:$VNC_PW" -o /dev/null -w '%{http_code}' https://127.0.0.1:6901/)
echo "KasmVNC HTTP $status"
[[ $status == 200 ]]
until grep -qs 'could not be downloaded' ~/.dotfiles.log; do sleep 0.5; done
[[ -O ~/.dotfiles.log && ! -e ~/.dotfiles ]]
CHECK
echo "$image desktop smoke test passed."
