#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
machine=$(uname -m)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/dbeaver/dbeaver/releases/download/$FEATURE_VERSION/dbeaver-ce-$FEATURE_VERSION-linux-$machine.tar.gz" -o dbeaver.tar.gz
echo "$FEATURE_SHA256  dbeaver.tar.gz" | sha256sum -c -
mkdir dbeaver
tar --no-same-owner -xzf dbeaver.tar.gz -C dbeaver --strip-components=1
# A failed install can run again in the same container.
rm -rf /opt/dbeaver
mv dbeaver /opt/dbeaver
ln -sf /opt/dbeaver/dbeaver /usr/local/bin/dbeaver
cat > /usr/share/applications/dbeaver.desktop <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=DBeaver
Comment=Database client
Exec=/opt/dbeaver/dbeaver
Icon=/opt/dbeaver/dbeaver.png
Categories=Development;Database;
StartupWMClass=DBeaver
DESKTOP
