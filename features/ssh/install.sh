#!/bin/bash
# Only the program is needed. session.sh starts it as the desktop user with its own settings.
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends openssh-server
rm -rf /var/lib/apt/lists/*
# The package makes host keys, which every session of the image would share.
rm -f /etc/ssh/ssh_host_*
# An image with systemd must not start the package's own server, which runs as root and accepts passwords.
for unit in ssh.service ssh.socket sshd.service; do ln -sfn /dev/null "/etc/systemd/system/$unit"; done
install -d /etc/systemd/system-generators
ln -sfn /dev/null /etc/systemd/system-generators/systemd-ssh-generator
install -Dm 0644 "$folder/sshd_config" /opt/codeup-kasm/ssh/sshd_config
# Outside the home folder, so a persistent profile keeps no keys and its permissions do not matter.
install -d -o 1000 -g 1000 -m 0700 /var/lib/codeup-ssh
