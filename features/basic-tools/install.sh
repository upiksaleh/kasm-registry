#!/bin/bash
set -eu
/opt/codeup-kasm/bin/install-packages.sh bat fd-find file fzf htop jq less nano ripgrep rsync shellcheck tmux tree unzip zip
# Ubuntu and Debian rename these two, because older packages use the names.
ln -sf /usr/bin/batcat /usr/local/bin/bat
ln -sf /usr/bin/fdfind /usr/local/bin/fd
