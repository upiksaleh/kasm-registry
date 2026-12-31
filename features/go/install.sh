#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
# The Go project publishes the same toolchain here for its own "go" command.
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://proxy.golang.org/golang.org/toolchain/@v/v0.0.1-go$FEATURE_VERSION.linux-$arch.zip" -o go.zip
echo "$FEATURE_SHA256  go.zip" | sha256sum -c -
python3 -I -m zipfile -e go.zip .
# A failed install can run again in the same container.
rm -rf /usr/local/go
mv golang.org/toolchain@* /usr/local/go
chmod -R u=rwX,go=rX /usr/local/go
chmod 0755 /usr/local/go/bin/* /usr/local/go/pkg/tool/*/*
ln -sf ../go/bin/{go,gofmt} /usr/local/bin/
