#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=nvim-linux-${arch/amd64/x86_64}
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/neovim/neovim/releases/download/v$FEATURE_VERSION/$release.tar.gz" -o neovim.tar.gz
echo "$FEATURE_SHA256  neovim.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf neovim.tar.gz
# A failed install can run again in the same container.
rm -rf /usr/local/lib/neovim
mv "$release" /usr/local/lib/neovim
chmod -R u=rwX,go=rX /usr/local/lib/neovim
ln -sf ../lib/neovim/bin/nvim /usr/local/bin/nvim
