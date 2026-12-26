#!/bin/bash
# Log in from another container, as a computer outside would. The keys only exist for this test.
docker run --rm --entrypoint /bin/bash -v "$work:/keys" "$image" -ec '
    cd /keys
    for type in ed25519 rsa; do ssh-keygen -q -t "$type" -N "" -C "$type test" -f "$type"; done
    ssh-keygen -q -t ed25519 -N "" -C wrong -f wrong
    chmod 644 *'
network=codeup-ssh-$$ containers=()
trap 'docker rm -f ${containers[@]+"${containers[@]}"} >/dev/null; docker network rm "$network" >/dev/null; rm -rf "$work"' EXIT
docker network create --internal "$network" >/dev/null

# Start a session like Kasm, without its desktop. Usage: session <form answers> [docker run arguments]
session() {
    printf '%s' "$1" > "$work/form.json"
    container=$(docker run -d --network "$network" --entrypoint /opt/codeup-kasm/bin/codeup-init \
        -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" "${@:2}" "$image" \
        bash -c '/opt/codeup-kasm/bin/session.sh; touch /tmp/ready; exec sleep infinity')
    containers+=("$container")
    timeout 60 docker exec "$container" bash -c 'until [[ -e /tmp/ready ]]; do sleep 0.1; done'
    address=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$container")
}
listens() { docker exec "$container" bash -c '(: < /dev/tcp/127.0.0.1/22) 2>/dev/null'; }
# Usage: login <key> <user> [ssh arguments and command]
login() {
    timeout 30 docker run --rm --network "$network" --entrypoint /bin/bash -v "$work:/keys:ro" "$image" -c '
        install -m 600 "/keys/$1" /tmp/key
        exec ssh -i /tmp/key -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR \
            "$2@$3" "${@:4}"' bash "$1" "$2" "$address" "${@:3}"
}
answer() { printf '{"CODEUP_SSH_KEY": "%s"%s}' "$(< "$work/$1.pub")" "${2:-}"; }
open='-e CODEUP_FORM_SSH=true'

# Without a key nothing listens, and the image holds no keys.
docker run --rm --entrypoint /bin/bash "$image" -c '! compgen -G "/etc/ssh/ssh_host_*" && [[ -z $(ls -A /var/lib/codeup-ssh) ]]'
session '{}' $open
if listens; then echo "SSH runs without a key" >&2; exit 1; fi

# A home folder that everyone can write to is no problem, and neither is an old key in it.
session "$(answer ed25519 ', "CODEUP_USERNAME": "test-user"')" $open -e VNC_PW=secret -e TZ=Asia/Makassar
docker exec "$container" bash -c 'chmod 777 /home/kasm-user; install -d -o 1000 -g 1000 -m 700 /home/kasm-user/.ssh'
docker exec -i "$container" bash -c 'cat > /home/kasm-user/.ssh/authorized_keys' < "$work/wrong.pub"
result=$(login ed25519 test-user 'echo "$(id -un):$(id -u) $HOME $LANG $(date +%z) $(umask) [$VNC_PW]"; sudo -n true 2>/dev/null && echo sudo || true')
[[ $result == "test-user:1000 /home/kasm-user en_US.UTF-8 +0800 0022 []" ]] || { echo "$result" >&2; exit 1; }
[[ $(login ed25519 test-user -tt 'tty; echo $SHELL') == /dev/pts/* ]]
# Files go both ways.
timeout 30 docker run --rm --network "$network" --entrypoint /bin/bash -v "$work:/keys:ro" "$image" -ec '
    install -m 600 /keys/ed25519 /tmp/key
    options="-i /tmp/key -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR"
    scp -q $options /etc/os-release "test-user@$1:copied"
    scp -q $options "test-user@$1:copied" /tmp/back
    cmp /etc/os-release /tmp/back' bash "$address"

refused() {
    local output
    if output=$(login "$@" 2>&1) || [[ $output != *"Permission denied (publickey)."* ]]; then
        echo "Expected a refusal for $*: $output" >&2
        return 1
    fi
}
refused wrong test-user true
refused ed25519 root true
refused ed25519 kasm-user true
# The server offers nothing but keys, also for an account that has a password.
docker exec "$container" bash -c 'echo test-user:secret | chpasswd'
refused wrong test-user -o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive true

# The server has no privileges, and a restarted container keeps the key that identifies it.
docker exec "$container" bash -c 'pids=$(pgrep sshd); [[ -n $pids ]]
    for pid in $pids; do grep -Eq "^Uid:[[:space:]]+1000[[:space:]]+1000[[:space:]]+1000" "/proc/$pid/status" && grep -Eq "^CapEff:[[:space:]]+0+$" "/proc/$pid/status" || exit 1; done'
host_key() { docker exec "$container" cat /var/lib/codeup-ssh/host_key.pub; }
first=$(host_key)
[[ $(docker exec "$container" stat -c %a:%u /var/lib/codeup-ssh/host_key) == 600:1000 ]]
docker exec "$container" grep -q "^SSH is on. User: test-user. Address: $address, port 22. Host key: SHA256:" /var/lib/codeup-ssh/message
docker exec "$container" rm /tmp/ready
docker restart -t 1 "$container" >/dev/null
timeout 60 docker exec "$container" bash -c 'until [[ -e /tmp/ready ]]; do sleep 0.1; done'
address=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$container")
[[ $(host_key) == "$first" && $(login ed25519 test-user whoami) == test-user ]]

# Another session has another host key. An RSA key is longer than the other answers. Sudo works if the user turned it on.
if grep -qx sudo <<< "$features"; then sudo='-e CODEUP_SUDO=true'; else sudo=; fi
session "$(answer rsa)" $open $sudo
[[ $(host_key) != "$first" && $(login rsa kasm-user "${sudo:+sudo -n }id -u") == "$([[ -n $sudo ]] && echo 0 || echo 1000)" ]]

# Only the administrator can open the field. A key in the workspace settings counts for every session.
session "$(answer ed25519)"
if listens; then echo "SSH runs although the administrator did not allow it" >&2; exit 1; fi
session "$(answer ed25519)" -e CODEUP_SSH_KEY="$(< "$work/rsa.pub")"
[[ $(login rsa kasm-user whoami) == kasm-user ]]
refused ed25519 kasm-user true

# Something else than one public key never starts the server.
for key in "$(head -c 60 "$work/ed25519.pub")" "command=\"id\" $(< "$work/wrong.pub")" "-----BEGIN OPENSSH PRIVATE KEY-----" \
    "$(< "$work/wrong.pub")\\n$(< "$work/rsa.pub")" "ssh-dss AAAAB3NzaC1kc3M="; do
    session "{\"CODEUP_SSH_KEY\": $(python3 -c 'import json, sys; print(json.dumps(sys.argv[1].replace("\\n", "\n")))' "$key")}" $open
    if listens; then echo "SSH runs with $key" >&2; exit 1; fi
done
