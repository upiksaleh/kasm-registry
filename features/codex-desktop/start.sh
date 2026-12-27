#!/bin/bash
# Download the app in the background, so the desktop opens right away. custom_startup.sh shows how far it is.
set -eu
state=/run/codeup-codex
# Kasm uses this variable to open the desktop without its app.
[[ -z ${DISABLE_CUSTOM_STARTUP:-} ]] || exit 0
[[ ! -x /usr/bin/chatgpt ]] || exit 0
rm -rf -- "$state"
install -d "$state"
# The desktop user asks for another try here.
install -d -o 1000 -g 1000 "$state/retry"
(
    exec &> "$state/install.log"
    until /opt/codeup-kasm/bin/install-codex; do
        touch "$state/failed"
        until [[ -e $state/retry/now ]]; do sleep 1; done
        rm -f -- "$state/retry/now" "$state/failed"
    done
    touch "$state/ready"
) &
