#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=tailscale_${FEATURE_VERSION}_$arch
curl -fsSL --retry 3 --connect-timeout 10 "https://pkgs.tailscale.com/stable/$release.tgz" -o tailscale.tgz
echo "$FEATURE_SHA256  tailscale.tgz" | sha256sum -c -
tar -xzf tailscale.tgz
install -m 0755 "$release/tailscale" "$release/tailscaled" /usr/local/bin
# The tailscale command looks here for the service, which session.sh runs as the desktop user.
install -d -o 1000 -g 1000 -m 0700 /run/tailscale
