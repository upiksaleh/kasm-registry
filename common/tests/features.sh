#!/bin/bash
# Run the test.sh of each feature that an image adds. Usage: features.sh <name> <image>
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
name=${1:?Pass the name of the image}
image=${2:?Pass the image to test}
features=$(python3 -B "$root/common/resolve_features.py" "$name")
source "$root/common/tests/helpers.sh"

while read -r feature; do
    [[ -n $feature ]] || continue
    folder=$root/features/$feature
    [[ -f $folder/test.sh ]] || continue
    echo "Testing $feature"
    (source "$folder/test.sh") </dev/null
done <<< "$features"

# Install the features that sessions can add, then run the same checks. This needs the network. The images built
# on ours run the same installers, so test them once.
grep -q '"from": "kasmweb/' "$root/images/$name/image.json" || exit 0
session_profile() {
    docker run --rm -i --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init -e "$pick=true" "$@" "$image" \
        /dockerstartup/kasm_default_profile.sh bash -euc '
            /opt/codeup-kasm/bin/session.sh </dev/null
            [[ $(< /var/lib/codeup-features/message) == "Ready to use: "* ]] || { cat /var/lib/codeup-features/*.log >&2; exit 1; }
            exec bash -eu'
}
while read -r feature _; do
    echo "Testing $feature, installed by a session"
    pick=${feature^^}
    pick=CODEUP_INSTALL_${pick//-/_}
    (
        profile() { session_profile "$@"; }
        folder=$root/features/$feature
        source "$folder/test.sh"
    ) </dev/null
done < <(docker run --rm --entrypoint cat "$image" /opt/codeup-kasm/session/on_demand.txt)
