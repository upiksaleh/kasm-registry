#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/ahmetb/kubectx/releases/download/v$FEATURE_VERSION/kubectx_v${FEATURE_VERSION}_linux_${arch/amd64/x86_64}.tar.gz" -o kubectx.tar.gz
echo "$FEATURE_SHA256  kubectx.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf kubectx.tar.gz kubectx
install -m 0755 kubectx /usr/local/bin/kubectx
