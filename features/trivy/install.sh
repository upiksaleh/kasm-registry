#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
case $arch in
    amd64) name=64bit ;;
    arm64) name=ARM64 ;;
esac
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/aquasecurity/trivy/releases/download/v$FEATURE_VERSION/trivy_${FEATURE_VERSION}_Linux-$name.tar.gz" -o trivy.tar.gz
echo "$FEATURE_SHA256  trivy.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf trivy.tar.gz trivy
install -m 0755 trivy /usr/local/bin/trivy
