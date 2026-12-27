#!/bin/bash
# Anthropic's terms do not let others distribute the app, so it is not in the image. Each session downloads it from Anthropic.
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
install -m 0644 "$folder/files/app.conf" /opt/codeup-kasm/app.conf
install -m 0755 "$folder/files/install-claude" /opt/codeup-kasm/bin/install-claude
ln -s /opt/codeup-kasm/bin/open-app /usr/local/bin/claude-desktop
