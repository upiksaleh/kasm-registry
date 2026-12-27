#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/derailed/k9s/releases/download/v$FEATURE_VERSION/k9s_Linux_$arch.tar.gz" -o k9s.tar.gz
echo "$FEATURE_SHA256  k9s.tar.gz" | sha256sum -c -
tar -xzf k9s.tar.gz k9s
install -m 0755 k9s /usr/local/bin/k9s
