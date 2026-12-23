#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
case "$arch" in
    amd64) sha=c020da3e2b9e6ab1484119034bfe4233aa2b1669fc10e2455edded020ccd0510 ;;
    arm64) sha=f776c79bfd8ab9c2ddef36a2a2c27b8b44f9cd0ab56f7e6ce1e39e5884a985db ;;
    *) echo "Unsupported Terraform architecture: $arch" >&2; exit 1 ;;
esac
curl -fsSL --retry 3 "https://releases.hashicorp.com/terraform/1.17.3/terraform_1.17.3_linux_$arch.zip" -o /tmp/terraform.zip
echo "$sha  /tmp/terraform.zip" | sha256sum -c -
python3 -m zipfile -e /tmp/terraform.zip /tmp/terraform
install -m 0755 /tmp/terraform/terraform /usr/local/bin/terraform
install -Dm 0644 /tmp/terraform/LICENSE.txt /usr/local/share/doc/terraform/LICENSE.txt
rm -r /tmp/terraform /tmp/terraform.zip
