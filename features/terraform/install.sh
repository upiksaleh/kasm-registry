#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://releases.hashicorp.com/terraform/$FEATURE_VERSION/terraform_${FEATURE_VERSION}_linux_$arch.zip" -o terraform.zip
echo "$FEATURE_SHA256  terraform.zip" | sha256sum -c -
python3 -I -m zipfile -e terraform.zip terraform
install -Dm 0644 terraform/LICENSE.txt /usr/local/share/doc/terraform/LICENSE.txt
install -m 0755 terraform/terraform /usr/local/bin/terraform
