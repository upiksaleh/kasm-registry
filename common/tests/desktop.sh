#!/bin/bash
# Start the complete desktop and check it from inside the container. Usage: desktop.sh <image>
set -euo pipefail
image=${1:?Pass the image to test}
source "$(dirname "$0")/mirror.sh"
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
# Sessions of an image without Zsh install it. SSH opens for a key that only exists for this test.
key=$(docker run --rm --entrypoint bash "$image" -ec 'ssh-keygen -q -t ed25519 -N "" -C test -f /tmp/key; cat /tmp/key')
public_key=$(docker run --rm -i --entrypoint bash "$image" -ec 'umask 077; cat > /tmp/key; ssh-keygen -y -f /tmp/key' <<< "$key")
# An image with one app would download and open it. This variable of Kasm leaves the app out.
container=$(docker run -d --shm-size=512m -e DISABLE_CUSTOM_STARTUP=1 -e VNC_PW -e CODEUP_SSH_KEY="$public_key" \
    -e CODEUP_DOTFILES=https://localhost:9/dotfiles -e CODEUP_INSTALL_ZSH=true -e CODEUP_SHELL=zsh "${options[@]}" "${mirror[@]}" "$image")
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

# The SSH server starts before the dotfiles. Another container logs in through the network.
address=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$container")
login=$(docker run --rm -i --entrypoint bash "$image" -ec 'umask 077; cat > /tmp/key
    ssh -i /tmp/key -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new "kasm-user@$1" \
        "id -un; echo \$SHELL; pgrep -c sshd >/dev/null && pgrep -u 0 sshd || echo no root server"' bash "$address" <<< "$key")
[[ $login == $'kasm-user\n/usr/bin/zsh\nno root server' ]] || { echo "SSH: $login" >&2; exit 1; }
echo "$image desktop smoke test passed."
