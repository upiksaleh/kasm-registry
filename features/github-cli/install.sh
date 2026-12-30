#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=gh_${FEATURE_VERSION}_linux_$arch
curl -fsSL --retry 3 --connect-timeout 10 "https://github.com/cli/cli/releases/download/v$FEATURE_VERSION/$release.tar.gz" -o gh.tar.gz
echo "$FEATURE_SHA256  gh.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf gh.tar.gz "$release/bin/gh"
install -m 0755 "$release/bin/gh" /usr/local/bin/gh
