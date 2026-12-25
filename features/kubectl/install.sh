#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 "https://dl.k8s.io/release/v$FEATURE_VERSION/bin/linux/$arch/kubectl" -o /tmp/kubectl
echo "$FEATURE_SHA256  /tmp/kubectl" | sha256sum -c -
install -m 0755 /tmp/kubectl /usr/local/bin/kubectl
rm /tmp/kubectl
