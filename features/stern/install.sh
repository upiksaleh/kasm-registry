#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/stern/stern/releases/download/v$FEATURE_VERSION/stern_${FEATURE_VERSION}_linux_$arch.tar.gz" -o stern.tar.gz
echo "$FEATURE_SHA256  stern.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf stern.tar.gz stern
install -m 0755 stern /usr/local/bin/stern
