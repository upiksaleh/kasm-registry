#!/bin/bash
# Start Docker as the desktop user and say what is wrong when it does not start. "restart" applies changed settings.
set -eu
export XDG_RUNTIME_DIR=/run/codeup-docker
log=$XDG_RUNTIME_DIR/docker.log
if [[ ${1:-} == restart ]]; then
    pkill -u 1000 -x dockerd || true
    # Docker gives running containers 10 seconds to stop.
    for _ in {1..60}; do
        pgrep -u 1000 -x rootlesskit >/dev/null || break
        sleep 0.5
    done
fi
if pgrep -u 1000 -x dockerd >/dev/null; then exit 0; fi

fail() {
    echo "$1" > "$XDG_RUNTIME_DIR/message"
    timeout 5 notify-send -i dialog-error "Docker is not running" "$1" 2>/dev/null || true
    echo "codeup-docker: $1" >&2
    exit 1
}

if [[ -e $XDG_RUNTIME_DIR/missing ]]; then
    fail "This workspace does not give Docker the permissions it needs. Ask your administrator to check its Docker Run Config Override."
fi
rm -rf -- "$XDG_RUNTIME_DIR"/{containerd,docker,docker.pid,docker.sock,dockerd-rootless,message}

# The user's own settings come on top of the ones in /etc/docker.
python3 -I - /etc/docker/daemon.json ~/.config/docker/daemon.json > "$XDG_RUNTIME_DIR/daemon.json" 2> "$log" <<'MERGE' ||
import json, os, sys
settings = {}
for path in filter(os.path.exists, sys.argv[1:]):
    with open(path) as file:
        for key, value in json.load(file).items():
            settings[key] = {**settings.get(key, {}), **value} if isinstance(value, dict) else value
print(json.dumps(settings))
MERGE
    fail "~/.config/docker/daemon.json is not valid JSON."

# The daemon shares the network of its containers. Otherwise they cannot use the DNS server of a Kasm network, 127.0.0.11.
# slirp4netns cannot use its sandbox, because the filter for system calls blocks pivot_root.
# With process IDs of its own, containers can use --pid=host, and nothing stays behind when Docker stops.
export DOCKERD_ROOTLESS_ROOTLESSKIT_DETACH_NETNS=false DOCKERD_ROOTLESS_ROOTLESSKIT_SLIRP4NETNS_SANDBOX=false
export DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=--pidns
PATH=/usr/local/lib/codeup-docker:$PATH setsid dockerd-rootless.sh \
    --config-file "$XDG_RUNTIME_DIR/daemon.json" --data-root /var/lib/docker &> "$log" &
for _ in {1..120}; do
    sleep 0.5
    ! docker --host "unix://$XDG_RUNTIME_DIR/docker.sock" info &>/dev/null || exit 0
    kill -0 "$!" 2>/dev/null || break
done
fail "Docker did not start. The reason is in $log. The server may block user namespaces."
