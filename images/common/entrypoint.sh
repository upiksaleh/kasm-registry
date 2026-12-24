#!/bin/bash
set -euo pipefail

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

resolve_shell() {
    if [[ $CODEUP_SHELL == auto ]]; then
        if [[ -x /usr/bin/zsh ]]; then
            CODEUP_SHELL=zsh
        elif [[ -x /usr/bin/fish ]]; then
            CODEUP_SHELL=fish
        else
            CODEUP_SHELL=bash
        fi
    fi
    case $CODEUP_SHELL in
        zsh|fish) export SHELL=/usr/bin/$CODEUP_SHELL ;;
        bash) export SHELL=/bin/bash ;;
        *) fail "CODEUP_SHELL must be auto, bash, zsh or fish." ;;
    esac
    [[ -x $SHELL ]] || fail "Selected shell is not installed."
}

check_theme() {
    [[ $CODEUP_OMZ_THEME =~ ^[a-zA-Z0-9_+-]+$ && -f /opt/oh-my-zsh/themes/$CODEUP_OMZ_THEME.zsh-theme ]] ||
        fail "CODEUP_OMZ_THEME must name an installed Oh My Zsh theme."
}

check_sudo() {
    [[ $CODEUP_SUDO == true || $CODEUP_SUDO == false ]] || fail "CODEUP_SUDO must be true or false."
}

# HTTPS only, without a user name, token, query or fragment.
check_dotfiles() {
    local LC_ALL=C
    [[ $CODEUP_DOTFILES =~ ^https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?(/[a-zA-Z0-9._~+-]+)+/?$ ]] ||
        fail "CODEUP_DOTFILES must be a public https:// repository address."
}

# Runs in a subshell, so a rejected answer leaves the workspace settings in place.
check_answer() (
    printf -v "$1" '%s' "$2"
    case $1 in
        CODEUP_USERNAME)
            username=$(resolve_username) || exit 1
            check_available "$username"
            # Renaming also renames the group. A name such as admin would match a sudo rule.
            if grep -Eqs "^[[:space:]]*%?$username[[:space:]]" /etc/sudoers /etc/sudoers.d/*; then
                fail "Username is reserved by a sudo rule."
            fi
            ;;
        CODEUP_SHELL) resolve_shell ;;
        CODEUP_OMZ_THEME) [[ ! -f /opt/oh-my-zsh/oh-my-zsh.sh ]] || check_theme ;;
        CODEUP_SUDO)
            [[ $CODEUP_FORM_SUDO == true ]] || fail "The workspace does not let users choose sudo access."
            check_sudo
            ;;
        CODEUP_DOTFILES)
            [[ $CODEUP_FORM_DOTFILES == true ]] || fail "The workspace does not let users choose dotfiles."
            check_dotfiles
            ;;
        CODEUP_GIT_NAME|CODEUP_GIT_EMAIL) ;;
        *) fail "Unsupported launch form setting." ;;
    esac
)

[[ $EUID == 0 ]] || fail 'Account setup requires root. In Kasm, set "user": "root" in Docker Run Config Override.'
[[ -x /dockerstartup/kasm_default_profile.sh ]] || fail "Missing Kasm core startup scripts."
export HOME=/root

# Keep Kasm's numeric IDs and home path for mounts, profile sync and audio.
current=$(id -nu 1000)
[[ $(id -g "$current") == 1000 ]] || fail "Expected primary GID 1000."

# Kasm writes the user's launch form answers here. Treat them as untrusted input.
launch_form=/dockerstartup/codeup_launch_form.json
CODEUP_FORM_WAIT=${CODEUP_FORM_WAIT:-0}
[[ $CODEUP_FORM_WAIT =~ ^[0-9]{1,2}$ ]] || fail "CODEUP_FORM_WAIT must be a number of seconds from 0 to 99."
CODEUP_FORM_SUDO=${CODEUP_FORM_SUDO:-false}
[[ $CODEUP_FORM_SUDO == true || $CODEUP_FORM_SUDO == false ]] || fail "CODEUP_FORM_SUDO must be true or false."
CODEUP_FORM_DOTFILES=${CODEUP_FORM_DOTFILES:-false}
[[ $CODEUP_FORM_DOTFILES == true || $CODEUP_FORM_DOTFILES == false ]] || fail "CODEUP_FORM_DOTFILES must be true or false."
if [[ -e $launch_form || $CODEUP_FORM_WAIT != 0 ]]; then
    while IFS= read -r -d '' key && IFS= read -r -d '' value; do
        if check_answer "$key" "$value"; then
            printf -v "$key" '%s' "$value"
        else
            echo "codeup-init: Ignored the launch form value for $key." >&2
        fi
    done < <(python3 -I /opt/codeup-kasm/bin/launch-form.py "$launch_form" "$CODEUP_FORM_WAIT")
fi

username=$(resolve_username)
resolve_shell
check_sudo
if [[ -f /opt/oh-my-zsh/oh-my-zsh.sh ]]; then
    export CODEUP_OMZ_THEME=${CODEUP_OMZ_THEME:-robbyrussell}
    check_theme
else
    unset CODEUP_OMZ_THEME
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

if [[ $CODEUP_SUDO == true ]]; then
    echo '#1000 ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/codeup
    chmod 0440 /etc/sudoers.d/codeup
    visudo -cf /etc/sudoers.d/codeup
else
    rm -f /etc/sudoers.d/codeup
fi

# Container-local Git defaults leave existing profile and repository settings intact.
if [[ -n ${CODEUP_GIT_NAME:-} ]]; then
    git config --system -- user.name "$CODEUP_GIT_NAME"
fi
if [[ -n ${CODEUP_GIT_EMAIL:-} ]]; then
    git config --system -- user.email "$CODEUP_GIT_EMAIL"
fi

# The desktop user downloads the repository after XFCE starts. See dotfiles.sh.
if [[ -n ${CODEUP_DOTFILES:-} ]] && (check_dotfiles); then
    export CODEUP_DOTFILES
else
    unset CODEUP_DOTFILES
fi

export HOME=/home/kasm-user USER=$username LOGNAME=$username
cd "$HOME"
# Without a readable .bashrc, Kasm copies its whole default profile again and stops at a dangling link.
setpriv --reuid=1000 --regid=1000 --init-groups bash -c '
    [[ ! -L .bashrc || -e .bashrc ]] || cp --remove-destination /home/kasm-default-profile/.bashrc .bashrc' || true
exec setpriv --reuid=1000 --regid=1000 --init-groups "$@"
