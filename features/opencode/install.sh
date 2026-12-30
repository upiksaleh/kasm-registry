#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/anomalyco/opencode/releases/download/v$FEATURE_VERSION/opencode-linux-${arch/amd64/x64}.tar.gz" -o opencode.tar.gz
echo "$FEATURE_SHA256  opencode.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf opencode.tar.gz opencode
install -m 0755 opencode /usr/local/bin/opencode
