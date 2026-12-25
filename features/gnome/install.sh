#!/bin/bash
# GNOME 50 has no X11 session, and KasmVNC is an X11 server. GNOME Shell therefore draws to a virtual monitor, and
# mutter's development viewer shows that monitor in a window that fills the KasmVNC display. See README.md.
set -eu
files=$(cd "$(dirname "$0")/files" && pwd)
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    ubuntu-session gnome-shell-extension-appindicator gnome-shell-extension-desktop-icons-ng gnome-shell-extension-ubuntu-dock \
    gnome-shell-extension-ubuntu-tiling-assistant \
    ubuntu-settings ubuntu-wallpapers yaru-theme-gtk yaru-theme-icon yaru-theme-sound \
    mutter-dev-bin dbus-user-session gnome-keyring libpam-systemd systemd-sysv wireplumber xdg-desktop-portal-gnome \
    file-roller gnome-calculator gnome-characters gnome-clocks gnome-control-center gnome-text-editor \
    loupe nautilus papers ptyxis resources yelp

target=/opt/codeup-kasm/gnome
install -d "$target/viewer/gtk-4.0"
# Ubuntu's viewer draws the mouse pointer into the picture, so every movement sends the whole screen to the browser.
"$files/viewer/build.sh" "$target/mutter-devkit"
rm -rf /var/lib/apt/lists/*
install -m 0755 "$files/desktop-init" /opt/codeup-kasm/bin/desktop-init
install -m 0755 "$files"/{kasm,session,viewer.sh} "$target/"
install -m 0644 "$files/gtk.css" "$target/viewer/gtk-4.0/"
install -m 0644 "$files"/codeup-{kasm,gnome}.service /etc/systemd/system/
# Kasm's own services for systemd belong to its Sysbox setup.
systemctl disable kasm.service kasm-setup.service
systemctl enable codeup-kasm.service codeup-gnome.service
systemctl set-default multi-user.target
# GNOME Shell starts the viewer by this path.
ln -sf "$target/viewer.sh" /usr/libexec/mutter-devkit
install -d /etc/systemd/user/org.gnome.Shell@ubuntu.service.d
printf '[Service]\nExecStart=\nExecStart=/usr/bin/gnome-shell --mode=%%i --devkit --wayland\n' \
    > /etc/systemd/user/org.gnome.Shell@ubuntu.service.d/codeup.conf

# These need a real machine or more permissions. A failed rtkit holds up the desktop for 25 seconds.
for unit in rtkit-daemon.service tmp.mount systemd-resolved.service systemd-networkd.service systemd-timesyncd.service \
    systemd-udevd.service power-profiles-daemon.service geoclue.service; do
    ln -sfn /dev/null "/etc/systemd/system/$unit"
done
# Their sandboxes need SYS_ADMIN, which this container does not have.
install -m 0644 "$files"/{polkit,colord}.service /etc/systemd/system/

# Kasm records its own PulseAudio server, so the programs must not use PipeWire's.
install -d /etc/environment.d
echo 'PULSE_SERVER=unix:/run/pulse/native' > /etc/environment.d/90-codeup-audio.conf
systemctl --global mask pipewire-pulse.service pipewire-pulse.socket gnome-initial-setup-first-login.service \
    gnome-initial-setup-copy-worker.service localsearch-3.service

# Kasm signs people in, and the desktop user has no password to unlock the screen with.
install -m 0644 "$files/90_codeup-gnome.gschema.override" /usr/share/glib-2.0/schemas/
glib-compile-schemas /usr/share/glib-2.0/schemas

extension=/usr/share/gnome-shell/extensions/kasm@codeup.id
install -d "$extension"
install -m 0644 "$files"/extension/* "$extension/"
mode=/usr/share/gnome-shell/modes/ubuntu.json
sed -i 's/"enabledExtensions": \[/&"kasm@codeup.id",/' "$mode"
grep -q kasm@codeup.id "$mode"

# Kasm's command waits for the process that it finds in START_DE. Without the permissions XFCE starts instead.
cat > "$(command -v desktop_ready)" <<'COMMAND'
#!/bin/bash
until pids=$(pidof mutter-devkit || pidof xfce4-session); do sleep 0.5; done
COMMAND

# XFCE stays as the fallback. Its programs would be second ones in GNOME's overview.
sed -i '/^\[Desktop Entry\]$/a OnlyShowIn=XFCE;' /usr/share/applications/{debian-xterm,debian-uxterm,light-locker-settings,thunar,thunar-bulk-rename,thunar-settings,thunar-volman-settings,xfce4-appfinder,xfce4-terminal}.desktop
