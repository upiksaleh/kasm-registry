#!/bin/bash
# Prepare what the desktop user cannot. session.sh starts Docker without root. A missing permission must not stop the desktop.
set -eu
run=/run/codeup-docker
view=/run/codeup-docker-view
rm -rf -- "$run"
install -d -o 1000 -g 1000 -m 0700 "$run"
# An administrator can mount a volume here.
install -d -o 1000 -g 1000 -m 0710 /var/lib/docker
ln -sfn "$run/docker.sock" /run/docker.sock
[[ ${CODEUP_SUDO:-} != true ]] || echo "codeup-init: Ignored CODEUP_SUDO. The Docker image has no sudo." >&2

# Docker hides parts of /proc and /sys, and Linux then refuses new ones for the containers inside. A complete copy of
# each allows them. The desktop user still has no more access to these files than on any Linux machine.
# The session's own /sys is read-only, and a network namespace gets a separate one.
show() {
    mkdir -p "$view/$1"
    mountpoint -q "$view/$1" || unshare --net mount -t "$1" -o nosuid,nodev,noexec "$1" "$view/$1"
}
missing=()
for device in /dev/fuse /dev/net/tun; do
    if [[ -c $device ]]; then chmod 0666 "$device"; else missing+=("$device"); fi
done
show proc && show sysfs || missing+=("SYS_ADMIN with apparmor=unconfined")
if ((${#missing[@]})); then
    printf '%s\n' "${missing[@]}" > "$run/missing"
    echo "codeup-init: Docker cannot run. The container lacks $(paste -sd, "$run/missing" | sed 's/,/, /g')." >&2
fi
