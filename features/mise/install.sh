#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/jdx/mise/releases/download/v$FEATURE_VERSION/mise-v$FEATURE_VERSION-linux-${arch/amd64/x64}.tar.gz" -o mise.tar.gz
echo "$FEATURE_SHA256  mise.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf mise.tar.gz
install -m 0755 mise/bin/mise /usr/local/bin/mise
# Bash reads this before ~/.bashrc. Zsh reads the other file after ~/.zshrc, once it is installed.
mkdir -p /opt/codeup-kasm/share/shell
echo '(( $+functions[_mise_hook] )) || eval "$(mise activate zsh)"' > /opt/codeup-kasm/share/shell/mise.zsh
grep -Fq 'mise activate bash' /etc/bash.bashrc || echo '[[ ! -x /usr/local/bin/mise ]] || eval "$(/usr/local/bin/mise activate bash)"' >> /etc/bash.bashrc
