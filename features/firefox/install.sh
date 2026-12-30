#!/bin/bash
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
. /etc/os-release
desktop=firefox
if [[ $ID == ubuntu ]]; then
    # Ubuntu has Firefox only as a snap package, which does not run in a container. Mozilla's team offers it for APT.
    cat > extra.sources <<SOURCES
Types: deb
URIs: https://ppa.launchpadcontent.net/mozillateam/ppa/ubuntu
Suites: $VERSION_CODENAME
Components: main
Signed-By: $folder/files/mozillateam.asc
SOURCES
    printf 'Package: firefox\nPin: release o=LP-PPA-mozillateam\nPin-Priority: 1001\n' > extra.preferences
else
    desktop=firefox-esr
fi
/opt/codeup-kasm/bin/install-packages.sh "$desktop" xdg-utils
# An upgrade by the user would bring back the snap package.
apt-mark hold "$desktop"
install -Dm 0644 "$folder/files/policies.json" "/etc/$desktop/policies/policies.json"

# Programs open links with these.
sed "s/firefox/$desktop/" "$folder/files/mimeapps.list" > /etc/xdg/mimeapps.list
chmod 0644 /etc/xdg/mimeapps.list
if [[ -e /etc/xdg/xfce4/helpers.rc ]]; then
    sed -i 's/^WebBrowser=.*/WebBrowser=firefox/' /etc/xdg/xfce4/helpers.rc
    grep -Fxq WebBrowser=firefox /etc/xdg/xfce4/helpers.rc
fi
# KasmOS has a button that says that there is no browser.
button=/usr/share/applications/browser.desktop
if grep -qs '^Exec=kdialog' "$button"; then sed -i "s/^Exec=.*/Exec=$desktop %u/" "$button"; fi
