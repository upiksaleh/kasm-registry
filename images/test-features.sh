#!/bin/bash
# Run the test.sh of each feature that an image adds. Use "core" as the workspace of a core image.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
workspace=${1:?Pass the workspace, or core}
core=${2:?Pass the core}
variant=${3-}
name=$core-$workspace-$variant
[[ $workspace != core ]] || name=core-$core
image=${4:-codeupid/kasm-$name:local}
features=$(python3 -B "$root/images/resolve_features.py" "$workspace" "$core" ${variant:+"$variant"})
source "$root/images/common/tests/helpers.sh"

while read -r feature; do
    [[ -n $feature ]] || continue
    folder=$root/features/$feature
    [[ -f $folder/test.sh ]] || continue
    echo "Testing $feature"
    (source "$folder/test.sh") </dev/null
done <<< "$features"
