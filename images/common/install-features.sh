#!/bin/bash
# Install the features that the workspace or its user picked for this session. entrypoint.sh runs this as root
# with checked answers. The downloads start in the background once the desktop is open.
set -uo pipefail
session=/opt/codeup-kasm/session
state=/var/lib/codeup-features
limit=300
umask 022

names=() labels=()
while read -r feature label; do
    pick=${feature^^}
    pick=CODEUP_INSTALL_${pick//-/_}
    # A restarted container still has what it installed before.
    if [[ ${!pick:-} == true && ! -e $state/$feature.done ]]; then
        names+=("$feature") labels+=("$label")
    fi
done < "$session/on_demand.txt"
((${#names[@]})) || exit 0

mkdir -p "$state"
# session.sh waits for this lock, then shows the message.
exec 9> "$state/lock"
flock 9

install_feature() {
    local work status=0
    # Only root can open this folder. The desktop user cannot plant a file or swap a checked download.
    work=$(mktemp -d "$state/work.XXXXXXXX") || return
    (cd "$work" && TMPDIR=$work exec timeout -k 10 "$limit" bash "$session/on_demand/$1.sh") &> "$state/$1.log" || status=$?
    rm -rf -- "$work"
    case $status in
        0) touch "$state/$1.done" ;;
        124|137) echo "Stopped after $((limit / 60)) minutes." >> "$state/$1.log" ;;
    esac
}

join() {
    local IFS=,
    local text="$*"
    echo "${text//,/, }"
}

(
    # Kasm opens the desktop after the network is ready, which can take a while behind an egress gateway.
    until [[ -e /tmp/.codeup-session.lock ]]; do sleep 1; done
    for feature in "${names[@]}"; do
        install_feature "$feature" 9>&- &
    done
    wait
    ready=() failed=()
    for i in "${!names[@]}"; do
        if [[ -e $state/${names[i]}.done ]]; then ready+=("${labels[i]}"); else failed+=("${labels[i]}"); fi
    done
    message=
    ((!${#failed[@]})) || message="Not installed: $(join "${failed[@]}"). See the logs in $state."
    ((!${#ready[@]})) || message+="${message:+ }Ready to use: $(join "${ready[@]}")."
    echo "$message" > "$state/message"
    echo "codeup-features: $message" >&2
) &
