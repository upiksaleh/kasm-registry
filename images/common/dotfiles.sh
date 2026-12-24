#!/bin/bash
# Set up the CODEUP_DOTFILES repository in the home folder. XFCE runs this as the desktop user
# after it starts, so a slow or broken repository cannot hold up the session.
set -uo pipefail
[[ -n ${CODEUP_DOTFILES:-} && $EUID != 0 ]] || exit 0

# XFCE can restart during a session. One run at a time is enough.
exec 9>"/tmp/.codeup-dotfiles.lock"
flock -n 9 || exit 0

repo=$HOME/.dotfiles
part=$HOME/.dotfiles.part
backup=$HOME/.dotfiles-backup/$(date +%Y%m%d-%H%M%S)
clone_timeout=300
install_timeout=600

: > "$HOME/.dotfiles.log"
exec 3>&1 >> "$HOME/.dotfiles.log" 2>&1

finish() {
    echo "$2"
    echo "codeup-dotfiles: $2" >&3
    timeout 5 notify-send -i "$1" Dotfiles "$2" 9>&- 2>/dev/null || true
    [[ $1 != dialog-error ]]
    exit
}

# Allow HTTPS only, never ask for a password and ignore Git settings from earlier dotfiles.
fetch() (
    ulimit -f 1048576
    exec env GIT_ALLOW_PROTOCOL=https GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false \
        timeout -k 10 "$clone_timeout" git "$@" </dev/null 9>&-
)

same_url() {
    local a=${1%/} b=${2%/}
    [[ ${a%.git} == "${b%.git}" ]]
}

keep_copy() {
    local copy=$backup/${1#"$HOME"/}
    mkdir -p -m 700 "$HOME/.dotfiles-backup"
    mkdir -p "${copy%/*}"
    "${@:2}" -T -- "$1" "$copy"
}

# Link a repository entry. Existing folders are merged and existing files move to the backup.
link() {
    local source=$1 target=$2 entry
    [[ $(readlink -- "$target") != "$source" ]] || return 0
    if [[ -d $source && -d $target ]]; then
        for entry in "$source"/*; do
            link "$entry" "$target/${entry##*/}"
        done
        return
    elif [[ -d $target ]]; then
        echo "Skipped ${target#"$HOME"/}: a folder with that name exists."
        return
    elif [[ -e $target || -L $target ]]; then
        keep_copy "$target" mv || return
    fi
    ln -sT -- "$source" "$target" && echo "Linked ${target#"$HOME"/}"
}

link_files() {
    local entry
    shopt -s dotglob nullglob
    for entry in "$repo"/.*; do
        case ${entry##*/} in
            .git|.github|.gitmodules) ;;
            *) link "$entry" "$HOME/${entry##*/}" ;;
        esac
    done
    shopt -u dotglob nullglob
}

unchanged() {
    [[ $(readlink -- "$1") == "$(readlink -- "$2")" ]] && { [[ -L $1 ]] || cmp -s -- "$1" "$2"; }
}

# Scripts often overwrite files such as ~/.bashrc. Keep the previous version of those they change.
run_script() {
    local file command=("./$1") status=0
    [[ -x $repo/$1 ]] || command=(bash "./$1")
    for file in "$HOME"/.[!.]*; do
        case ${file##*/} in
            *history|*authority|.dotfiles.log|.kasmpasswd|.wget-hsts|.zcompdump*) continue ;;
        esac
        if [[ -L $file || ( -f $file && $(stat -c %s -- "$file") -le 1048576 ) ]]; then
            keep_copy "$file" cp -a
        fi
    done
    echo "Running $1"
    # A script that never stops printing must not fill the disk through the log.
    (cd "$repo" && exec timeout -k 10 "$install_timeout" "${command[@]}" </dev/null 3>&- 9>&-) \
        > >(exec 9>&-; head -c 1048576; exec cat >/dev/null) 2>&1 || status=$?
    sleep 0.2
    for file in "$backup"/.[!.]*; do
        if [[ -e $file || -L $file ]] && unchanged "$file" "$HOME/${file##*/}"; then rm -f -- "$file"; fi
    done
    return "$status"
}

echo "Dotfiles from $CODEUP_DOTFILES, $(date)"
updated=true
if [[ ! -e $repo && ! -L $repo ]]; then
    rm -rf -- "$part"
    if ! fetch clone --depth 1 -- "$CODEUP_DOTFILES" "$part"; then
        rm -rf -- "$part"
        finish dialog-error "The repository could not be downloaded. See ~/.dotfiles.log."
    fi
    mv -T -- "$part" "$repo" || finish dialog-error "The repository could not be saved. See ~/.dotfiles.log."
elif same_url "$(git --git-dir="$repo/.git" config --get remote.origin.url)" "$CODEUP_DOTFILES"; then
    # Local commits and edits stay. Git refuses an update that would overwrite them.
    fetch -C "$repo" pull --ff-only --no-recurse-submodules || updated=false
else
    finish dialog-error "~/.dotfiles holds something else, so it was left alone. Rename it to use the new repository."
fi

commit=$(git --git-dir="$repo/.git" rev-parse --verify -q HEAD) || finish dialog-error "The repository is empty."
applied=$repo/.git/codeup-applied
if [[ $(cat "$applied" 2>/dev/null) == "$commit" ]]; then
    [[ $updated == true ]] || finish dialog-warning "Update failed. Your saved copy is still in use. See ~/.dotfiles.log."
    echo "Already set up."
    exit 0
fi

if [[ -f $repo/.gitmodules ]]; then
    fetch -C "$repo" submodule update --init --recursive --depth 1 || echo "Some submodules could not be downloaded."
fi

# The same names, in the same order, as GitHub Codespaces.
script=
for name in install.sh install bootstrap.sh bootstrap script/bootstrap setup.sh setup script/setup; do
    if [[ -f $repo/$name ]]; then
        script=$name
        break
    fi
done
status=0
if [[ -n $script ]]; then
    run_script "$script" || status=$?
else
    link_files
fi

# Most Zsh dotfiles load Oh My Zsh from the home folder. Offer the bundled copy.
if [[ -f /opt/oh-my-zsh/oh-my-zsh.sh && ! -e ~/.oh-my-zsh && ! -L ~/.oh-my-zsh ]] && grep -qs '\.oh-my-zsh' ~/.zshrc; then
    ln -s /opt/oh-my-zsh ~/.oh-my-zsh
fi

if [[ -d $backup ]]; then
    find "$backup" -depth -type d -empty -delete
    rmdir --ignore-fail-on-non-empty "$HOME/.dotfiles-backup"
    [[ ! -d $backup ]] || echo "Previous files are in $backup"
fi
case $status in
    0) ;;
    124|137) finish dialog-error "$script was stopped after $((install_timeout / 60)) minutes. See ~/.dotfiles.log." ;;
    *) finish dialog-error "$script failed with exit code $status. See ~/.dotfiles.log." ;;
esac
echo "$commit" > "$applied"
finish dialog-information "Your dotfiles are ready. Open a new terminal to use them."
