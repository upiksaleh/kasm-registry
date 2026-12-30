#!/bin/bash
# Runs inside the image as the desktop user, without network access.
set -Eeuo pipefail
[[ $(id -u) == 1000 ]]
work=$(mktemp -d)
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.com
openssl req -x509 -nodes -days 2 -newkey rsa:2048 -keyout "$work/key" -out "$work/cert" \
    -subj /CN=localhost -addext subjectAltName=DNS:localhost 2>/dev/null
cat "$work/key" "$work/cert" > "$work/server.pem"
git init -q -b main "$work/source"
echo text > "$work/source/file"
printf '#!/bin/sh\ntouch ~/wrong\n' > "$work/source/install.sh"
git -C "$work/source" add -A
git -C "$work/source" commit -qm one
git -C "$work/source" commit -qm two --allow-empty
mkdir "$work/served"
git clone -q --bare "$work/source" "$work/served/my.app.git"
git clone -q --bare "$work/source" "$work/served/.ssh"
python3 /git-server.py "$work/served" "$work/server.pem" &
trap 'kill %1' EXIT
export GIT_SSL_CAINFO=$work/cert
timeout 15 bash -c 'until (: < /dev/tcp/127.0.0.1/8443) 2>/dev/null; do sleep 0.1; done'
sed 's/^clone_timeout=.*/clone_timeout=3/' /opt/codeup-kasm/session/repository/session.sh > "$work/session.sh"
grep -q '^clone_timeout=3$' "$work/session.sh"
clone() { CODEUP_REPOSITORY=https://localhost:8443/$1 bash "$work/session.sh"; }
rejects() {
    if clone "$1"; then echo "Unexpectedly accepted $1" >&2; false; fi
}

env -u CODEUP_REPOSITORY bash "$work/session.sh"
[[ ! -e ~/projects ]]

# The whole history, ready to push from, and nothing in it runs.
clone my.app.git/
[[ $(cat ~/projects/my.app/file) == text && $(git -C ~/projects/my.app rev-list --count HEAD) == 2 ]]
[[ $(git -C ~/projects/my.app remote get-url origin) == https://localhost:8443/my.app.git/ && ! -e ~/wrong ]]
[[ $(ls -A ~/projects) == my.app ]]

# Work from an earlier session stays.
echo mine > ~/projects/my.app/file
clone my.app.git
[[ $(cat ~/projects/my.app/file) == mine ]]

for name in missing hang insecure/app private/app .ssh; do
    rejects "$name"
    [[ $(ls -A ~/projects | grep -vxE 'my\.app|clone\.log' | wc -l) == 0 ]]
done
grep -q . ~/projects/clone.log
echo "Repository checks passed."
