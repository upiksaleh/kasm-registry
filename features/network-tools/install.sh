#!/bin/bash
set -eu
packages=(bind9-dnsutils iproute2 iputils-ping mtr-tiny netcat-openbsd nmap openssl tcpdump traceroute whois)
/opt/codeup-kasm/bin/install-packages.sh "${packages[@]}"
