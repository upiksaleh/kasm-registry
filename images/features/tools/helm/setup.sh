#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
case "$arch" in
    amd64) sha=6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656 ;;
    arm64) sha=4df87b2eb63600185b960efb3eb16524e4cc50a0165555943639fae4ca462637 ;;
    *) echo "Unsupported Helm architecture: $arch" >&2; exit 1 ;;
esac
curl -fsSL --retry 3 "https://get.helm.sh/helm-v4.3.3-linux-$arch.tar.gz" -o /tmp/helm.tar.gz
echo "$sha  /tmp/helm.tar.gz" | sha256sum -c -
tar -xzf /tmp/helm.tar.gz --no-same-owner -C /usr/local/bin --strip-components=1 "linux-$arch/helm"
rm /tmp/helm.tar.gz
