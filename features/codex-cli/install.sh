#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
# OpenAI's own npm package holds the finished program, so Node.js is not needed.
curl -fsSL --retry 3 --connect-timeout 10 "https://registry.npmjs.org/@openai/codex/-/codex-$FEATURE_VERSION-linux-${arch/amd64/x64}.tgz" -o codex.tgz
echo "$FEATURE_SHA256  codex.tgz" | sha256sum -c -
tar -xzf codex.tgz --no-same-owner
# Codex finds its search tool and its sandbox next to itself, so keep the folder together.
rm -rf /usr/local/lib/codex-cli
mv package/vendor/*-linux-musl /usr/local/lib/codex-cli
chmod -R u=rwX,go=rX /usr/local/lib/codex-cli
ln -sf ../lib/codex-cli/bin/codex /usr/local/bin/codex
