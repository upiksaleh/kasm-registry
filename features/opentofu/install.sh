#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/opentofu/opentofu/releases/download/v$FEATURE_VERSION/tofu_${FEATURE_VERSION}_linux_$arch.tar.gz" -o tofu.tar.gz
echo "$FEATURE_SHA256  tofu.tar.gz" | sha256sum -c -
tar -xzf tofu.tar.gz tofu LICENSE
install -Dm 0644 LICENSE /usr/local/share/doc/opentofu/LICENSE
install -m 0755 tofu /usr/local/bin/tofu
