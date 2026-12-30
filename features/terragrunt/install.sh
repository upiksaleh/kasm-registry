#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/gruntwork-io/terragrunt/releases/download/v$FEATURE_VERSION/terragrunt_linux_$arch" -o terragrunt
echo "$FEATURE_SHA256  terragrunt" | sha256sum -c -
install -m 0755 terragrunt /usr/local/bin/terragrunt
