#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
cpu=${arch/amd64/x64}
# GitHub's own npm package holds the finished program, so Node.js is not needed.
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://registry.npmjs.org/@github/copilot-linux-$cpu/-/copilot-linux-$cpu-$FEATURE_VERSION.tgz" -o copilot.tgz
echo "$FEATURE_SHA256  copilot.tgz" | sha256sum -c -
tar --no-same-owner -xzf copilot.tgz
install -m 0755 package/copilot /usr/local/bin/copilot
