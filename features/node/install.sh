#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=node-v$FEATURE_VERSION-linux-${arch/amd64/x64}
curl -fsSL --retry 3 --connect-timeout 10 "https://nodejs.org/dist/v$FEATURE_VERSION/$release.tar.xz" -o node.tar.xz
echo "$FEATURE_SHA256  node.tar.xz" | sha256sum -c -
# Node.js needs this library on ARM64, and the images only have it on AMD64.
ldconfig -p | grep -q 'libatomic\.so\.1' || /opt/codeup-kasm/bin/install-packages.sh libatomic1
tar --no-same-owner -xJf node.tar.xz -C /usr/local --strip-components=1 "$release"/{bin,include,lib,share}
# "npm install -g" works without root. entrypoint.sh has this folder in the PATH.
mkdir -p /usr/local/etc
echo 'prefix=${HOME}/.local' > /usr/local/etc/npmrc
