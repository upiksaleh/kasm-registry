#!/bin/bash
# Check the Linux distribution, the programs of every desktop and the login shell. Usage: system.sh <name> <image>
set -euo pipefail
name=${1:?Pass the name of the image}
image=${2:?Pass the image to test}
source "$(dirname "$0")/helpers.sh"

profile -e IMAGE_NAME="$name" <<'CHECK'
source /etc/os-release
release=$ID-$VERSION_CODENAME terminal=xfce4-terminal
# KasmOS is Kasm's name for its KDE desktop on Debian 12.
if [[ $release == debian-bookworm && ${START_DE:-} == kde5 ]]; then
    release=kasmos terminal=io.elementary.terminal
fi
# The name of an image on Kasm's says which distribution it has.
[[ $IMAGE_NAME != kasm-* || $IMAGE_NAME- == *"-$release-"* ]]
[[ $(id -u):$(id -g) == 1000:1000 && $(whoami) == kasm-user ]]
[[ ! -e /features/install.sh && ! -e /plan && ! -e /src/common ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:"$SHELL" && $CODEUP_SHELL == "${SHELL##*/}" ]]
for program in "$terminal" git ssh curl; do command -v "$program"; done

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
echo "$image system checks passed."
