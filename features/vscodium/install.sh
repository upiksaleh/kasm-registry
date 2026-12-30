#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/VSCodium/vscodium/releases/download/$FEATURE_VERSION/codium_${FEATURE_VERSION}_$arch.deb" -o codium.deb
echo "$FEATURE_SHA256  codium.deb" | sha256sum -c -
/opt/codeup-kasm/bin/install-packages.sh "$PWD/codium.deb"
# Kasm's containers block the sandbox of Electron, unless the administrator allows it. The keyring would ask for a password of its own.
cat > /usr/local/bin/codium <<'START'
#!/bin/bash
args=(--password-store=basic)
unshare --map-root-user --pid --fork true 2>/dev/null || args+=(--no-sandbox)
exec /usr/bin/codium "${args[@]}" "$@"
START
chmod 0755 /usr/local/bin/codium
mapfile -t entries < <(grep -l '^Exec=/usr/share/codium/codium' /usr/share/applications/*.desktop)
sed -i 's|^Exec=/usr/share/codium/codium|Exec=/usr/local/bin/codium|' "${entries[@]}"
