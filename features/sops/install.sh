#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/getsops/sops/releases/download/v$FEATURE_VERSION/sops-v$FEATURE_VERSION.linux.$arch" -o sops
echo "$FEATURE_SHA256  sops" | sha256sum -c -
install -m 0755 sops /usr/local/bin/sops
