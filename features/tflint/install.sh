#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/terraform-linters/tflint/releases/download/v$FEATURE_VERSION/tflint_linux_$arch.zip" -o tflint.zip
echo "$FEATURE_SHA256  tflint.zip" | sha256sum -c -
python3 -I -m zipfile -e tflint.zip .
install -m 0755 tflint /usr/local/bin/tflint
