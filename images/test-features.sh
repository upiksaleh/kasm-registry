#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
workspace=${1:?Pass the workspace}
core=${2:?Pass the core}
variant=${3:?Pass the variant}
image=${4:-codeupid/kasm-$core-$workspace-$variant:local}
features=$(python3 -B "$root/images/resolve_features.py" "$workspace" "$core" "$variant")

# Each test gets a fresh user profile and no container network access.
profile() {
    docker run --rm -i --network none --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init \
        -e EXPECT_FEATURES="$features" "$@" "$image" /dockerstartup/kasm_default_profile.sh bash -eu
}

while read -r feature; do
    [[ -n $feature ]] || continue
    check="$root/features/$feature/test.sh"
    [[ -f $check ]] || continue
    echo "Testing $feature"
    (source "$check") </dev/null
done <<< "$features"
