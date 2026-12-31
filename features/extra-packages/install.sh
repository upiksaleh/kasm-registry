#!/bin/bash
set -eu
names=${CODEUP_EXTRA_PACKAGES:-}
read -ra names <<< "${names//,/ }"
((${#names[@]})) || { echo "No packages were named."; exit 1; }
# A name is only a name here, not a pattern for many of them. Nothing that the desktop has may go away for a new package.
/opt/codeup-kasm/bin/install-packages.sh -o APT::Cmd::Pattern-Only=true --no-remove "${names[@]}"
