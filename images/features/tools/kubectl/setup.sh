#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
case "$arch" in
    amd64) sha=1926169e7cc6b4db41157ea544fb523ef2bf610602d2685839e5628fea9c6cdd ;;
    arm64) sha=221b7e17e75568a6b65f8c73e8c2db5392784c0083328b83e9c80e603817eee0 ;;
    *) echo "Unsupported kubectl architecture: $arch" >&2; exit 1 ;;
esac
curl -fsSL --retry 3 "https://dl.k8s.io/release/v1.38.0/bin/linux/$arch/kubectl" -o /tmp/kubectl
echo "$sha  /tmp/kubectl" | sha256sum -c -
install -m 0755 /tmp/kubectl /usr/local/bin/kubectl
rm /tmp/kubectl
