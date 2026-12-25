#!/bin/bash
# Test an image and its desktop. Usage: common/test.sh <name> [image]
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
name=${1:?Pass the name of a folder in images/}
image=${2:-codeupid/$name:local}

# An image with its own Dockerfile knows best what to check. Its test.sh can run the tests in common/tests/ too.
if [[ -e $root/images/$name/Dockerfile ]]; then
    exec "$root/images/$name/test.sh" "$image"
fi

"$root/common/tests/system.sh" "$name" "$image"
# The images built on ours start with the same scripts, so test them once.
if grep -q '"from": "kasmweb/' "$root/images/$name/image.json"; then
    "$root/common/tests/account.sh" "$image"
fi
"$root/common/tests/features.sh" "$name" "$image"
# An image can check its own programs.
if [[ -e $root/images/$name/test.sh ]]; then
    "$root/images/$name/test.sh" "$image"
fi
"$root/common/tests/desktop.sh" "$image"
