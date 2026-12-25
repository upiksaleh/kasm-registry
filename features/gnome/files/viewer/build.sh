#!/bin/bash
# Build GNOME's viewer from Ubuntu's source package with pointer.patch and write it to $1. Leaves no package behind.
set -eu
output=$1
files=$(cd "$(dirname "$0")" && pwd)
export DEBIAN_FRONTEND=noninteractive
sed 's/^Types: deb$/Types: deb-src/' /etc/apt/sources.list.d/ubuntu.sources > /etc/apt/sources.list.d/viewer-source.sources
installed() { dpkg-query -W -f '${db:Status-Abbrev} ${Package}:${Architecture}\n' | sed -n 's/^ii  //p'; }
installed > packages
apt-get update
apt-get install -y --no-install-recommends \
    dpkg-dev gcc libadwaita-1-dev libdrm-dev libei-dev libgtk-4-dev libpipewire-0.3-dev meson patch pkgconf
apt-get source mutter
source=$(echo mutter-*/)
patch -d "$source" -p1 --fuzz=0 < "$files/pointer.patch"
cp "$files/meson.build" "$source"
meson setup build "$source"
meson compile -C build
install -m 0755 build/mutter-devkit "$output"
installed | grep -Fxvf packages | xargs apt-get purge -y
diff packages <(installed)
rm /etc/apt/sources.list.d/viewer-source.sources
