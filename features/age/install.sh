#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/FiloSottile/age/releases/download/v$FEATURE_VERSION/age-v$FEATURE_VERSION-linux-$arch.tar.gz" -o age.tar.gz
echo "$FEATURE_SHA256  age.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf age.tar.gz
install -m 0755 age/age age/age-keygen /usr/local/bin/
