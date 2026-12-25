#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/netbirdio/netbird/releases/download/v$FEATURE_VERSION/netbird_${FEATURE_VERSION}_linux_$arch.tar.gz" -o netbird.tar.gz
echo "$FEATURE_SHA256  netbird.tar.gz" | sha256sum -c -
tar -xzf netbird.tar.gz
install -Dm 0755 netbird /usr/local/lib/netbird/netbird
# On a desktop, NetBird expects a browser in the same session to finish the sign-in. These images have none.
# Without the desktop variables it shows a link with a code, which works in the browser of any device.
cat > /usr/local/bin/netbird <<'COMMAND'
#!/bin/sh
unset DISPLAY WAYLAND_DISPLAY BROWSER DESKTOP_SESSION XDG_CURRENT_DESKTOP XDG_SESSION_TYPE
exec /usr/local/lib/netbird/netbird "$@"
COMMAND
chmod 0755 /usr/local/bin/netbird
# The netbird command looks here for the service, which session.sh runs as the desktop user.
install -d -o 1000 -g 1000 -m 0700 /run/netbird
