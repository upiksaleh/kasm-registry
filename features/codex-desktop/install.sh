#!/bin/bash
# OpenAI does not allow others to distribute the app, so it is not in the image. Each session downloads it from OpenAI.
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
install -m 0644 "$folder/files/app.conf" /opt/codeup-kasm/app.conf
install -m 0755 "$folder/files/install-codex" /opt/codeup-kasm/bin/install-codex
ln -s /opt/codeup-kasm/bin/open-app /usr/local/bin/chatgpt
echo x-scheme-handler/codex=chatgpt.desktop >> /etc/xdg/mimeapps.list
