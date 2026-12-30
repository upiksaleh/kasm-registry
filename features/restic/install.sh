#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/restic/restic/releases/download/v$FEATURE_VERSION/restic_${FEATURE_VERSION}_linux_$arch.bz2" -o restic.bz2
echo "$FEATURE_SHA256  restic.bz2" | sha256sum -c -
# The images have no bunzip2.
python3 -I -c 'import bz2, shutil; shutil.copyfileobj(bz2.open("restic.bz2"), open("restic", "wb"))'
install -m 0755 restic /usr/local/bin/restic
