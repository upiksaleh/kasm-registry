#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
# Anthropic's own npm package holds the finished program, so Node.js is not needed.
package=claude-code-linux-${arch/amd64/x64}
curl -fsSL --retry 3 --connect-timeout 10 "https://registry.npmjs.org/@anthropic-ai/$package/-/$package-$FEATURE_VERSION.tgz" -o claude.tgz
echo "$FEATURE_SHA256  claude.tgz" | sha256sum -c -
tar -xzf claude.tgz
install -m 0755 package/claude /usr/local/bin/claude

# As Anthropic advises for a pinned version. Updates would fill a persistent profile with copies that no session uses.
mkdir -p /etc/claude-code/managed-settings.d
echo '{"env": {"DISABLE_AUTOUPDATER": "1", "DISABLE_INSTALLATION_CHECKS": "1"}}' > /etc/claude-code/managed-settings.d/codeup.json
