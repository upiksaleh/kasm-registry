#!/bin/bash
# Run an SSH server for the key in CODEUP_SSH_KEY. It runs as the desktop user, so it can log in nobody else, and a flaw
# in it gives no root access. Docker lets every user of a container open port 22.
set -eu
[[ -n ${CODEUP_SSH_KEY:-} ]] || exit 0
if pgrep -u 1000 -x sshd >/dev/null; then exit 0; fi
umask 077
state=/var/lib/codeup-ssh
cd "$state"
user=$(id -un)

finish() {
    echo "$2" > message
    echo "codeup-ssh: $2" >&2
    timeout 5 notify-send SSH "$2" -i "$1" 2>/dev/null || true
    [[ $1 != dialog-error ]]
    exit
}

rm -f sshd.pid
echo "$CODEUP_SSH_KEY" > authorized_keys
ssh-keygen -l -f authorized_keys > /dev/null 2>&1 ||
    finish dialog-error "SSH is off, because the public key is incomplete. Copy the whole line from your .pub file."
# Each session has its own host key. A restarted container keeps it.
[[ -s host_key ]] || ssh-keygen -q -t ed25519 -N '' -C "$user" -f host_key

# The server does not pass on its own environment, which holds the password of the session.
# Files made over SSH get the usual permissions.
(umask 022; exec /usr/sbin/sshd -f /opt/codeup-kasm/ssh/sshd_config -E "$state/sshd.log" -o "AllowUsers=$user" \
    -o "SetEnv=LANG=${LANG:-C.UTF-8} LC_ALL=${LC_ALL:-${LANG:-C.UTF-8}}") || true
# sshd writes this file once it listens.
for _ in {1..50}; do
    [[ ! -s sshd.pid ]] || break
    sleep 0.1
done
[[ -s sshd.pid ]] || finish dialog-error "SSH did not start. The reason is in $state/sshd.log."
fingerprint=$(ssh-keygen -l -f host_key.pub | cut -d ' ' -f 2)
finish dialog-information "SSH is on. User: $user. Address: $(hostname -I | awk '{ print $1 }'), port 22. Host key: $fingerprint"
