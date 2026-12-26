#!/bin/bash
# KasmOS is Kasm's own KDE Plasma desktop. Its vnc_startup.sh starts Plasma without our help, so this only
# prepares what the other desktops have too.
set -eu
[[ $START_DE == kde5 ]]

# Open the terminal with Ctrl+Alt+T in new profiles. Plasma starts programs for a shortcut in /, not in the home folder.
shortcuts=/home/kasm-default-profile/.config/kglobalshortcutsrc
kwriteconfig5 --file "$shortcuts" --group io.elementary.terminal.desktop --key _k_friendly_name Terminal
kwriteconfig5 --file "$shortcuts" --group io.elementary.terminal.desktop --key _launch 'Ctrl+Alt+T,none,Terminal'
sed -i '/^\[Desktop Entry\]$/a Path=/home/kasm-user' /usr/share/applications/io.elementary.terminal.desktop
