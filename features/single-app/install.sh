#!/bin/bash
# Prepare a desktop that shows one app. The feature of the app adds app.conf, its installer and its link type. See README.md.
set -eu
folder=$(cd "$(dirname "$0")" && pwd)
export DEBIAN_FRONTEND=noninteractive

# Kasm has these settings for its own images with one app: no panel, no icons and no menu on the desktop. Its keyboard
# shortcuts stay out, so Ctrl+Alt+T still opens a terminal.
apt-get purge -y xfce4-panel
profile=/home/kasm-default-profile/.config/xfce4/xfconf
cp "$profile"/single-application-xfce-perchannel-xml/{xfce4-desktop,xfwm4}.xml "$profile/xfce-perchannel-xml/"

# The app and the tools for a session can need APT at the same time.
echo 'DPkg::Lock::Timeout "300";' > /etc/apt/apt.conf.d/90codeup-app
install -m 0755 "$folder/files/open-app" /opt/codeup-kasm/bin/open-app
install -m 0755 "$folder/files/custom_startup.sh" /dockerstartup/custom_startup.sh
