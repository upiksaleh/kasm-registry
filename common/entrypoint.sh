#!/bin/bash
# Prepare the session as root, then start Kasm as the desktop user. This file sets up the account.
# Everything else belongs to a feature. See features/README.md.
set -euo pipefail
session=/opt/codeup-kasm/session
features=/var/lib/codeup-features

fail() {
    echo "codeup-init: $1" >&2
    exit 1
}

resolve_username() {
    local LC_ALL=C username=$CODEUP_USERNAME
    if [[ $username == auto ]]; then
        [[ -n ${KASM_USER:-} ]] || fail "CODEUP_USERNAME=auto requires KASM_USER at startup."
        username=${KASM_USER%%@*}
        username=${username,,}
        username=${username//[^a-z0-9_-]/_}
    fi
    [[ $username =~ ^[a-z_][a-z0-9_-]{0,31}$ ]] || fail "Invalid CODEUP_USERNAME."
    printf '%s' "$username"
}

check_available() {
    [[ $1 == "$current" ]] && return
    if getent passwd "$1" >/dev/null || getent group "$1" >/dev/null; then
        fail "Username or group already exists."
    fi
}

# The shell can come with a feature that install-features.sh still has to install for this session. Until then
# /opt/codeup-kasm/shell/<name> takes its place, so terminals can wait for it.
resolve_shell() {
    local feature shell choice=$CODEUP_SHELL first= missing=" "
    while read -r feature shell _; do
        [[ $shell != . ]] || continue
        pick=${feature^^}
        pick=CODEUP_INSTALL_${pick//-/_}
        if [[ $choice == "$feature" ]]; then
            export "$pick=true" CODEUP_SHELL=$shell
        fi
        [[ ${!pick:-} == true ]] || continue
        first=${first:-$shell}
        # A restarted container still has what it installed before.
        [[ -e $features/$feature.done ]] || missing+="$shell "
    done < "$session/on_demand.txt"
    if [[ $choice == auto ]]; then
        # Features list the shells they install. The first one wins, and those in the image come first.
        read -r CODEUP_SHELL < "$session/shells.txt" || CODEUP_SHELL=${first:-bash}
    fi
    case $CODEUP_SHELL in
        bash) export SHELL=/bin/bash ;;
        *) export SHELL=/usr/bin/$CODEUP_SHELL ;;
    esac
    waiting=false
    if [[ $missing == *" $CODEUP_SHELL "* ]]; then
        waiting=true SHELL=/opt/codeup-kasm/shell/$CODEUP_SHELL
        return
    fi
    [[ -x $SHELL ]] && grep -Fxq "$SHELL" /etc/shells || fail "Selected shell is not installed."
}

# settings.py has checked the format. The account also has to fit this container.
# Runs in a subshell, so a rejected answer leaves the workspace settings in place.
check_answer() (
    case $1 in
        CODEUP_USERNAME)
            CODEUP_USERNAME=$2
            username=$(resolve_username) || exit 1
            check_available "$username"
            # Renaming also renames the group. A name such as admin would match a sudo rule.
            if grep -Eqs "^[[:space:]]*%?$username[[:space:]]" /etc/sudoers /etc/sudoers.d/*; then
                fail "Username is reserved by a sudo rule."
            fi
            ;;
        CODEUP_SHELL)
            CODEUP_SHELL=$2
            resolve_shell
            ;;
    esac
)

[[ $EUID == 0 ]] || fail 'Account setup requires root. In Kasm, set "user": "root" in Docker Run Config Override.'
[[ -x /dockerstartup/kasm_default_profile.sh ]] || fail "Missing Kasm core startup scripts."
export HOME=/root

# Keep Kasm's numeric IDs and home path for mounts, profile sync and audio.
current=$(id -nu 1000)
[[ $(id -g "$current") == 1000 ]] || fail "Expected primary GID 1000."

# Kasm writes the user's launch form answers here.
launch_form=/dockerstartup/codeup_launch_form.json
CODEUP_FORM_WAIT=${CODEUP_FORM_WAIT:-0}
[[ $CODEUP_FORM_WAIT =~ ^[0-9]{1,2}$ ]] || fail "CODEUP_FORM_WAIT must be a number of seconds from 0 to 99."
# The workspace values come first, then the accepted answers replace them.
mapfile -d '' -t values < <(exec python3 -I /opt/codeup-kasm/bin/settings.py \
    "$session/settings.json" "$launch_form" "$CODEUP_FORM_WAIT")
wait "$!" || fail "Correct the workspace settings above."
for ((i = 0; i < ${#values[@]}; i += 3)); do
    key=${values[i]} value=${values[i + 1]} source=${values[i + 2]}
    if [[ $source == form ]] && ! check_answer "$key" "$value"; then
        echo "codeup-init: Ignored the launch form value for $key." >&2
    elif [[ -n $value ]]; then
        export "$key=$value"
    else
        unset "$key"
    fi
done
unset values key value source

username=$(resolve_username)
resolve_shell
rm -f "$features/shell"
if [[ $waiting == true ]]; then
    install -d /opt/codeup-kasm/shell "$features"
    ln -sfn ../bin/waiting-shell.sh "$SHELL"
    echo "$CODEUP_SHELL" > "$features/shell"
fi
check_available "$username"
if [[ $username != "$current" ]]; then
    usermod -l "$username" "$current"
    groupmod -n "$username" "$(id -ng "$username")"
    # Kasm runs session hooks as kasm-user. Keep that name as an alias of the same account.
    if ! getent passwd kasm-user >/dev/null; then
        useradd --non-unique --uid 1000 --gid 1000 --no-create-home --home-dir /home/kasm-user --shell "$SHELL" kasm-user
    fi
fi
usermod -s "$SHELL" "$username"

while read -r feature; do
    [[ ! -e $session/$feature/start.sh ]] ||
        "$session/$feature/start.sh" </dev/null || fail "The $feature feature could not be set up."
done < "$session/features.txt"
/opt/codeup-kasm/bin/install-features.sh </dev/null || echo "codeup-init: The picked features could not be installed." >&2

export HOME=/home/kasm-user USER=$username LOGNAME=$username
# Programs that users install for themselves, such as with npm or uv, go here. The ones of the system come first.
[[ :$PATH: == *:$HOME/.local/bin:* ]] || export PATH=$PATH:$HOME/.local/bin
cd "$HOME"
# Without a readable .bashrc, Kasm copies its whole default profile again and stops at a dangling link.
setpriv --reuid=1000 --regid=1000 --init-groups bash -c '
    [[ ! -L .bashrc || -e .bashrc ]] || cp --remove-destination /home/kasm-default-profile/.bashrc .bashrc' || true
# A desktop that needs systemd starts Kasm with it. Any other command, such as one from a test, runs directly.
if [[ $$ == 1 && ${2:-} == /dockerstartup/vnc_startup.sh && -x /opt/codeup-kasm/bin/desktop-init ]] &&
    /opt/codeup-kasm/bin/desktop-init check; then
    exec /opt/codeup-kasm/bin/desktop-init "$@"
fi
exec setpriv --reuid=1000 --regid=1000 --init-groups "$@"
