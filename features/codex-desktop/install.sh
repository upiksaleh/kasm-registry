#!/bin/bash
# Prepare a desktop that shows one app. OpenAI does not allow others to distribute the app, so it is not in the image.
# start.sh downloads it from OpenAI for each session.
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
export DEBIAN_FRONTEND=noninteractive

# Ubuntu has Firefox only as a snap package, which does not run in a container. Mozilla's team offers it for APT.
source=/etc/apt/sources.list.d/mozillateam.list
pin=/etc/apt/preferences.d/mozillateam
key=/etc/apt/keyrings/mozillateam.asc
install -Dm 0644 "$folder/files/mozillateam.asc" "$key"
. /etc/os-release
echo "deb [signed-by=$key] https://ppa.launchpadcontent.net/mozillateam/ppa/ubuntu $VERSION_CODENAME main" > "$source"
printf 'Package: firefox\nPin: release o=LP-PPA-mozillateam\nPin-Priority: 1001\n' > "$pin"
apt-get update
apt-get install -y --no-install-recommends firefox xdg-utils
apt-mark hold firefox
rm -rf /var/lib/apt/lists/* "$source" "$pin" "$key"
install -Dm 0644 "$folder/files/policies.json" /etc/firefox/policies/policies.json

# The app opens the sign-in page in the browser, which hands the result back with a codex:// link. The app's package
# also registers it for web pages, so without these defaults the sign-in page would open in the app again.
install -Dm 0644 "$folder/files/mimeapps.list" /etc/xdg/mimeapps.list
sed -i 's/^WebBrowser=.*/WebBrowser=firefox/' /etc/xdg/xfce4/helpers.rc
grep -Fxq WebBrowser=firefox /etc/xdg/xfce4/helpers.rc

# Kasm has these settings for its own images with one app: no panel, no icons and no menu on the desktop. Its keyboard
# shortcuts stay out, so Ctrl+Alt+T still opens a terminal.
apt-get purge -y xfce4-panel
profile=/home/kasm-default-profile/.config/xfce4/xfconf
cp "$profile"/single-application-xfce-perchannel-xml/{xfce4-desktop,xfwm4}.xml "$profile/xfce-perchannel-xml/"

# The app and the tools for a session can need APT at the same time.
echo 'DPkg::Lock::Timeout "300";' > /etc/apt/apt.conf.d/90codeup-codex
install -m 0755 "$folder/files/install-codex" /opt/codeup-kasm/bin/install-codex
install -m 0755 "$folder/files/chatgpt" /usr/local/bin/chatgpt
install -m 0755 "$folder/files/custom_startup.sh" /dockerstartup/custom_startup.sh
