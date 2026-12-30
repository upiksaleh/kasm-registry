#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/jesseduffield/lazygit/releases/download/v$FEATURE_VERSION/lazygit_${FEATURE_VERSION}_linux_${arch/amd64/x86_64}.tar.gz" \
    -o lazygit.tar.gz
echo "$FEATURE_SHA256  lazygit.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf lazygit.tar.gz lazygit
install -m 0755 lazygit /usr/local/bin/lazygit
