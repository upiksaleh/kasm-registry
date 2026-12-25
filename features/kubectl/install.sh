#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 "https://dl.k8s.io/release/v$FEATURE_VERSION/bin/linux/$arch/kubectl" -o kubectl
echo "$FEATURE_SHA256  kubectl" | sha256sum -c -
install -m 0755 kubectl /usr/local/bin/kubectl
