#!/bin/bash
set -eu
release=uv-$(uname -m)-unknown-linux-gnu
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/astral-sh/uv/releases/download/$FEATURE_VERSION/$release.tar.gz" -o uv.tar.gz
echo "$FEATURE_SHA256  uv.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf uv.tar.gz
install -m 0755 "$release/uv" "$release/uvx" /usr/local/bin/
