#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/helmfile/helmfile/releases/download/v$FEATURE_VERSION/helmfile_${FEATURE_VERSION}_linux_$arch.tar.gz" -o helmfile.tar.gz
echo "$FEATURE_SHA256  helmfile.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf helmfile.tar.gz helmfile
install -m 0755 helmfile /usr/local/bin/helmfile
