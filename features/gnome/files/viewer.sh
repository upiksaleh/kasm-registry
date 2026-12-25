#!/bin/bash
# Show GNOME's virtual monitor in the KasmVNC display. GNOME Shell starts this with the display of its own programs.
unset WAYLAND_DISPLAY
# Without a graphics card, Cairo is the fastest, because it draws only what changed.
export GSK_RENDERER=cairo
export DISPLAY=:1 XAUTHORITY=$HOME/.Xauthority GDK_BACKEND=x11 XDG_CONFIG_HOME=/opt/codeup-kasm/gnome/viewer
exec /opt/codeup-kasm/gnome/mutter-devkit "$@"
