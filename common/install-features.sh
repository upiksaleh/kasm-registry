#!/bin/bash
# Install the features that the workspace or its user picked for this session. entrypoint.sh runs this as root
# with checked answers. The downloads start in the background once the desktop is open.
set -uo pipefail
session=/opt/codeup-kasm/session
state=/var/lib/codeup-features
limit=600
umask 022

# Each line has the name of a feature, its shell, the features to install first and its label. The first ones come first.
declare -A picked=()
while read -r feature _ depends _; do
    pick=${feature^^}
    pick=CODEUP_INSTALL_${pick//-/_}
    [[ ${!pick:-} != true ]] || for name in "$feature" ${depends//,/ }; do picked[$name]=true; done
done < "$session/on_demand.txt"
names=() labels=() shells=() tools=()
while read -r feature shell _ label; do
    # A restarted container still has what it installed before.
    [[ -v picked[$feature] && ! -e $state/$feature.done ]] || continue
    names+=("$feature") labels+=("$label")
    if [[ $shell == . ]]; then tools+=("$feature"); else shells+=("$feature"); fi
done < "$session/on_demand.txt"
((${#names[@]})) || exit 0

mkdir -p "$state"
# session.sh waits for this lock, then shows the message.
exec 9> "$state/lock"
flock 9
# install-packages.sh keeps its package lists here while the features install. Those of a restarted container are old.
rm -rf "$state/apt"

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

# Oh My Zsh needs Zsh, so shells install one after another.
install_shells() {
    local feature user shell=/bin/bash
    for feature in "$@"; do install_feature "$feature"; done
    # entrypoint.sh gave the account a shell that waits for this one.
    if [[ -s $state/shell ]]; then
        shell=/usr/bin/$(< "$state/shell")
        [[ -x $shell ]] || shell=/bin/bash
        for user in $(awk -F: '$3 == 1000 { print $1 }' /etc/passwd); do usermod -s "$shell" "$user"; done
        rm -f "$state/shell"
    fi
}

join() {
    local IFS=,
    local text="$*"
    echo "${text//,/, }"
}

(
    # Kasm opens the desktop after the network is ready, which can take a while behind an egress gateway.
    until [[ -e /tmp/.codeup-session.lock ]]; do sleep 1; done
    install_shells "${shells[@]}" 9>&- &
    for feature in "${tools[@]}"; do
        install_feature "$feature" 9>&- &
    done
    wait
    rm -rf "$state/apt"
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
