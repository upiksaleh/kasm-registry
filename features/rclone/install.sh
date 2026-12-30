#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=rclone-v$FEATURE_VERSION-linux-$arch
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/rclone/rclone/releases/download/v$FEATURE_VERSION/$release.zip" -o rclone.zip
echo "$FEATURE_SHA256  rclone.zip" | sha256sum -c -
python3 -I -m zipfile -e rclone.zip .
install -m 0755 "$release/rclone" /usr/local/bin/rclone
