#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/cloudflare/cloudflared/releases/download/$FEATURE_VERSION/cloudflared-linux-$arch" -o cloudflared
echo "$FEATURE_SHA256  cloudflared" | sha256sum -c -
install -m 0755 cloudflared /usr/local/bin/cloudflared
