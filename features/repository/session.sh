#!/bin/bash
# Clone the CODEUP_REPOSITORY repository into ~/projects.
set -uo pipefail
[[ -n ${CODEUP_REPOSITORY:-} ]] || exit 0

address=${CODEUP_REPOSITORY%/}
name=${address##*/}
name=${name%.git}
target=$HOME/projects/$name
part=$HOME/projects/.$name.part
log=$HOME/projects/clone.log
clone_timeout=600

finish() {
    echo "codeup-repository: $2"
    timeout 5 notify-send "Git repository" "$2" -i "$1" 2>/dev/null || true
    [[ $1 != dialog-error ]]
    exit
}

[[ $name =~ ^[a-zA-Z0-9_][a-zA-Z0-9._~+-]*$ ]] || finish dialog-error "This repository name cannot be used as a folder."
# A persistent profile has it from an earlier session. It may hold work, so leave it alone.
[[ ! -e $target && ! -L $target ]] || exit 0
mkdir -p "$HOME/projects" || finish dialog-error "The folder ~/projects could not be created."
rm -rf -- "$part"

# Allow HTTPS only and never ask for a password. The Git settings of the user could point the address elsewhere.
if (
    ulimit -f 2097152
    exec env GIT_ALLOW_PROTOCOL=https GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false \
        timeout -k 10 "$clone_timeout" git clone -- "$CODEUP_REPOSITORY" "$part"
) </dev/null &> "$log" && mv -T -- "$part" "$target"; then
    rm -f -- "$log"
    finish dialog-information "$name is ready in ~/projects/$name."
fi
rm -rf -- "$part"
finish dialog-error "$name could not be cloned. Is it public? See ~/projects/clone.log."
