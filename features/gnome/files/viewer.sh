#!/bin/bash
# Show GNOME's virtual monitor in the KasmVNC display. GNOME Shell starts this with the display of its own programs.
unset WAYLAND_DISPLAY
export DISPLAY=:1 XAUTHORITY=$HOME/.Xauthority GDK_BACKEND=x11 XDG_CONFIG_HOME=/opt/codeup-kasm/gnome/viewer
exec /opt/codeup-kasm/gnome/mutter-devkit "$@"
