#!/bin/bash
# Run the test.sh of each feature that an image adds. Usage: features.sh <name> <image>
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
name=${1:?Pass the name of the image}
image=${2:?Pass the image to test}
features=$(python3 -B "$root/common/resolve_features.py" "$name")

while read -r feature; do
    [[ -n $feature ]] || continue
    folder=$root/features/$feature
    [[ -f $folder/test.sh ]] || continue
    echo "Testing $feature"
    (source "$root/common/tests/helpers.sh"; source "$folder/test.sh") </dev/null
done <<< "$features"

# Install the features that sessions can add, then run the same checks. This needs the network. The images built
# on ours run the same installers, so test them once. Only a shell can find other prerequisites there.
offered=$(docker run --rm --entrypoint cat "$image" /opt/codeup-kasm/session/on_demand.txt)
grep -q '"from": "kasmweb/' "$root/images/$name/image.json" || offered=$(awk '$2 != "."' <<< "$offered")
mirror=()
sources=$(docker run --rm --entrypoint cat "$image" /etc/apt/sources.list.d/ubuntu.sources 2>/dev/null) || sources=
if [[ ${GITHUB_ACTIONS:-} == true && $sources == *//archive.ubuntu.com/* ]]; then
    # Ubuntu's own server is sometimes too slow for GitHub's runners to finish within a session's time limit. They have
    # a mirror nearby.
    file=$(mktemp)
    sed -E 's#//(archive|security)\.ubuntu\.com/#//azure.archive.ubuntu.com/#' <<< "$sources" > "$file"
    chmod 644 "$file"
    mirror=(-v "$file:/etc/apt/sources.list.d/ubuntu.sources:ro")
fi
session_profile() {
    docker run --rm -i "${mirror[@]}" --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init -e DISABLE_CUSTOM_STARTUP=1 \
        -e "$pick=true" "$@" "$image" /dockerstartup/kasm_default_profile.sh bash -euc '
            SECONDS=0
            /opt/codeup-kasm/bin/session.sh </dev/null
            echo "$(< /var/lib/codeup-features/message) Took $SECONDS seconds."
            [[ $(< /var/lib/codeup-features/message) == "Ready to use: "* ]] || { cat /var/lib/codeup-features/*.log >&2; exit 1; }
            # A new terminal starts the shell through the one that waited for it.
            [[ $SHELL == /bin/bash ]] || export SHELL=$("$SHELL" -c "echo \$SHELL")
            [[ $(getent passwd 1000) == *:"$SHELL" ]]
            exec bash -eu'
}
while read -r feature _; do
    [[ -n $feature ]] || continue
    echo "Testing $feature, installed by a session"
    pick=${feature^^}
    pick=CODEUP_INSTALL_${pick//-/_}
    (
        source "$root/common/tests/helpers.sh"
        profile() { session_profile "$@"; }
        folder=$root/features/$feature
        source "$folder/test.sh"
    ) </dev/null
done <<< "$offered"
