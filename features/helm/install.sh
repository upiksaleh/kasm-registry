#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 "https://get.helm.sh/helm-v$FEATURE_VERSION-linux-$arch.tar.gz" -o helm.tar.gz
echo "$FEATURE_SHA256  helm.tar.gz" | sha256sum -c -
tar -xzf helm.tar.gz
install -m 0755 "linux-$arch/helm" /usr/local/bin/helm
