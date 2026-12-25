#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 "https://releases.hashicorp.com/terraform/$FEATURE_VERSION/terraform_${FEATURE_VERSION}_linux_$arch.zip" -o /tmp/terraform.zip
echo "$FEATURE_SHA256  /tmp/terraform.zip" | sha256sum -c -
python3 -m zipfile -e /tmp/terraform.zip /tmp/terraform
install -m 0755 /tmp/terraform/terraform /usr/local/bin/terraform
install -Dm 0644 /tmp/terraform/LICENSE.txt /usr/local/share/doc/terraform/LICENSE.txt
rm -r /tmp/terraform /tmp/terraform.zip
