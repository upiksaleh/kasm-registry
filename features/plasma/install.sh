#!/bin/bash
# KasmVNC is an X11 server, so this is Plasma's X11 session. Kasm's vnc_startup.sh starts it with START_DE=kde5.
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    plasma-desktop plasma-workspace plasma-session-x11 kwin-x11 kubuntu-settings-desktop \
    ark dolphin gwenview kate kde-spectacle konsole okular plasma-systemmonitor systemsettings \
    breeze-gtk-theme kde-config-gtk-style kde-config-screenlocker kio-extras plasma-pa xdg-desktop-portal-kde
rm -rf /var/lib/apt/lists/*

startup=/dockerstartup/vnc_startup.sh
grep -q '"${START_DE}" == "kde5"' "$startup"
sed -i '1a export START_XFCE4=0 START_DE=kde5 XDG_RUNTIME_DIR=/run/user/1000 XDG_SESSION_TYPE=x11' "$startup"
# Kasm's command waits for the process that it finds in START_DE.
sed -i '1a START_DE=plasmashell' "$(command -v desktop_ready)"

# Kasm signs people in, and the desktop user has no password to unlock the screen or a wallet with.
# File indexing would run in every new session.
printf '[Daemon]\nAutolock=false\nLockOnResume=false\n' > /etc/xdg/kscreenlockerrc
printf '[Wallet]\nEnabled=false\n' > /etc/xdg/kwalletrc
printf '[Basic Settings]\nIndexing-Enabled=false\n' > /etc/xdg/baloofilerc
# Without a graphics card, window effects cost CPU time, and windows can open without their title bar.
printf '[Compositing]\nEnabled=false\n' > /etc/xdg/kwinrc
# This one looks for a camera every five seconds and logs that there is none.
rm "$(dpkg -L plasma-workspace | grep '/org.kde.plasma.cameraindicator.so$')"

# Kubuntu's panel and menu show a software center and a browser, which are not in the image.
sed -i "/^ *app_software_str,$/d; s|'preferred://browser'|'applications:org.kde.kate.desktop'|" \
    /usr/share/plasma/layout-templates/org.kubuntu.desktop.defaultPanel/contents/layout.js
sed -i 's|org.kubuntu.manage-software.desktop;||; s|preferred://browser;||' /etc/xdg/kicker-extra-favoritesrc
sed -i '/^\[Desktop Entry\]$/a NoDisplay=true' /usr/share/applications/org.kubuntu.{driver-manager,manage-software}.desktop

# Kasm's XFCE stays in the image, because its scripts use parts of it. Its programs would be second ones in the menu.
sed -i '/^\[Desktop Entry\]$/a OnlyShowIn=XFCE;' /usr/share/applications/{debian-xterm,debian-uxterm,light-locker-settings,thunar,thunar-bulk-rename,thunar-settings,thunar-volman-settings,xfce4-appfinder,xfce4-terminal}.desktop
