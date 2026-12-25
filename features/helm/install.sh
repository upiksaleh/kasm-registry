#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 "https://get.helm.sh/helm-v$FEATURE_VERSION-linux-$arch.tar.gz" -o /tmp/helm.tar.gz
echo "$FEATURE_SHA256  /tmp/helm.tar.gz" | sha256sum -c -
tar -xzf /tmp/helm.tar.gz --no-same-owner -C /usr/local/bin --strip-components=1 "linux-$arch/helm"
rm /tmp/helm.tar.gz
