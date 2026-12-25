#!/bin/bash
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
workspace=${recipe##*/}
core=${1:-ubuntu-noble}
variant=${2:-zsh}
image=${3:-codeupid/kasm-$core-$workspace-$variant:local}
features=$(python3 -B "$recipe/../../resolve_features.py" "$workspace" "$core" "$variant")

docker run --rm -i --network none --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -e EXPECT_FEATURES="$features" "$image" /dockerstartup/kasm_default_profile.sh bash -eu <<'CHECK'
[[ $(id -u):$(id -g) == 1000:1000 && $(whoami) == kasm-user ]]
[[ ! -e /features/install.sh && ! -e /plan ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:"$SHELL" && $CODEUP_SHELL == "${SHELL##*/}" ]]
for program in xfce4-terminal git ssh curl; do command -v "$program"; done

# The first shell among the features becomes the login shell.
expected=/bin/bash
while read -r shell; do
    grep -Fxq "/usr/bin/$shell" /etc/shells
    [[ -x /usr/bin/$shell ]]
    [[ $expected != /bin/bash ]] || expected=/usr/bin/$shell
done < /opt/codeup-kasm/session/shells.txt
[[ $SHELL == "$expected" ]]
CHECK

docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -e CODEUP_SHELL=bash "$image" bash -ec '[[ $SHELL == /bin/bash && $(getent passwd 1000) == *:/bin/bash ]]'
echo "$image runtime checks passed."
