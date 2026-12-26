#!/bin/bash
# Runs inside the image as the desktop user, without network access.
set -Eeuo pipefail
[[ $(id -u) == 1000 ]]
tests=$(dirname "$0")
work=$(mktemp -d)
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.com
openssl req -x509 -nodes -days 2 -newkey rsa:2048 -keyout "$work/key" -out "$work/cert" \
    -subj /CN=localhost -addext subjectAltName=DNS:localhost 2>/dev/null
cat "$work/key" "$work/cert" > "$work/server.pem"
mkdir "$work/served"
python3 "$tests/git-server.py" "$work/served" "$work/server.pem" &
trap 'kill %1' EXIT
export GIT_SSL_CAINFO=$work/cert
timeout 15 bash -c 'until (: < /dev/tcp/127.0.0.1/8443) 2>/dev/null; do sleep 0.1; done'

# The same script with low limits, for repositories that are too large or never finish.
sed -e 's/^clone_timeout=.*/clone_timeout=3/' -e 's/^install_timeout=.*/install_timeout=3/' \
    -e 's/ulimit -f .*/ulimit -f 200/' \
    /opt/codeup-kasm/session/dotfiles/session.sh > "$work/session.sh"
[[ $(grep -Ec '^(clone|install)_timeout=3$|ulimit -f 200$' "$work/session.sh") == 3 ]]

case_name=
begin() {
    case_name=$1
    echo "Dotfiles: $1"
    export HOME=$work/homes/${1// /-}
    mkdir -p "$HOME"
    cp -rp /home/kasm-default-profile/. "$HOME/"
}
trap 'echo "Failed: $case_name" >&2; cat "$HOME/.dotfiles.log" >&2 || true' ERR

# Usage: publish <name> <path> <content> [<path> <content>]...
publish() {
    local source=$work/source/$1 name=$1
    shift
    if [[ ! -d $source ]]; then
        git init -q -b main "$source"
        git init -q --bare -b main "$work/served/$name"
    fi
    while (($#)); do
        mkdir -p "$(dirname "$source/$1")"
        printf '%s\n' "$2" > "$source/$1"
        [[ $2 != '#!'* ]] || chmod +x "$source/$1"
        shift 2
    done
    git -C "$source" add -A
    git -C "$source" commit -qm update
    git -C "$source" push -q "$work/served/$name" main
}

setup() { CODEUP_DOTFILES=https://localhost:8443/$1 bash "$work/session.sh"; }
rejects() {
    if setup "$1"; then echo "Unexpectedly accepted $1" >&2; false; fi
    [[ ! -e $HOME/.dotfiles.part ]]
}
logged() { grep -q "$1" "$HOME/.dotfiles.log"; }
backups() { find "$HOME" -path "$HOME/.dotfiles-backup/*/*" ! -type d | wc -l; }

begin "no setting"
before=$(find "$HOME" | sort)
env -u CODEUP_DOTFILES /opt/codeup-kasm/session/dotfiles/session.sh
CODEUP_DOTFILES='' /opt/codeup-kasm/session/dotfiles/session.sh
[[ $(find "$HOME" | sort) == "$before" ]]

begin "links without a script"
publish links .bashrc 'alias hi=hello' .config/tool/settings 'a=1' .config/xfce4/note text .gitignore '*.swp' \
    .github/workflows/ci.yml x README.md text notes text
# KasmOS has no such folder.
mkdir -p "$HOME/.config/tool" "$HOME/.config/xfce4"
echo mine > "$HOME/.config/tool/settings"
echo other > "$HOME/.config/tool/other"
setup links
[[ $(readlink ~/.bashrc) == "$HOME/.dotfiles/.bashrc" && $(readlink ~/.gitignore) == "$HOME/.dotfiles/.gitignore" ]]
[[ $(cat ~/.config/tool/settings) == a=1 && $(cat ~/.config/tool/other) == other && -L ~/.config/xfce4/note ]]
[[ ! -L ~/.config && ! -L ~/.config/xfce4 && ! -e ~/.github && ! -e ~/README.md && ! -e ~/notes && ! -e ~/.git ]]
[[ $(cat ~/.dotfiles-backup/*/.config/tool/settings) == mine && $(backups) == 2 ]]
cmp ~/.dotfiles-backup/*/.bashrc /home/kasm-default-profile/.bashrc

# The next session changes nothing until the repository changes.
rm ~/.bashrc
echo local > ~/.bashrc
setup links.git/
[[ $(cat ~/.bashrc) == local && $(backups) == 2 ]]
logged 'Already set up'
sleep 1
publish links .vimrc 'set number'
setup links
[[ $(cat ~/.vimrc) == 'set number' && -L ~/.bashrc && $(backups) == 3 ]]
grep -rqx local ~/.dotfiles-backup

# Local work in ~/.dotfiles survives, even when an update cannot be merged.
echo '" mine' >> ~/.dotfiles/.vimrc
publish links .vimrc 'set nonumber'
setup links
grep -q '" mine' ~/.vimrc
logged 'Update failed'
rejects other
[[ $(cat ~/.dotfiles/.config/tool/settings) == a=1 ]]

begin "install script"
publish script install.sh '#!/bin/bash
[[ $PWD == ~/.dotfiles && $(id -u) == 1000 ]] || exit 9
echo run >> ~/runs
echo "from script" > ~/.bashrc
ln -sf ~/.dotfiles/vimrc ~/.vimrc' bootstrap.sh '#!/bin/bash
touch ~/wrong' vimrc 'set number' .hidden text
echo 'set list' > ~/.vimrc
echo keep > ~/.profile
setup script
setup script
[[ $(cat ~/runs) == run && $(cat ~/.bashrc) == 'from script' && ! -e ~/wrong && ! -e ~/.hidden ]]
[[ $(cat ~/.dotfiles-backup/*/.vimrc) == 'set list' && $(backups) == 2 && $(cat ~/.profile) == keep ]]
publish script vimrc 'set nonumber'
setup script
[[ $(cat ~/runs) == $'run\nrun' && $(cat ~/.vimrc) == 'set nonumber' ]]

begin "script without execute permission"
publish plain script/setup 'touch ~/done'
setup plain
[[ -e ~/done ]]

begin "failing script"
publish failing setup.sh '#!/bin/sh
echo problem >&2
exit 3'
rejects failing
logged problem
logged 'setup.sh failed with exit code 3'
[[ $(backups) == 0 ]]
publish failing setup.sh '#!/bin/sh
touch ~/fixed'
setup failing
[[ -e ~/fixed ]]

begin "script that asks for a password"
publish asks install '#!/bin/bash
sudo -k; sudo true && touch ~/root
read -r answer </dev/tty
exit 0'
setup asks
[[ ! -e ~/root ]]

begin "hanging script"
publish endless install '#!/bin/sh
yes &
sleep 60'
rejects endless
logged 'install was stopped'
[[ $(stat -c %s ~/.dotfiles.log) -le 1100000 ]]
if pgrep -x yes; then false; fi

begin "repositories that cannot be downloaded"
publish huge data text
head -c 1000000 /dev/urandom > "$work/source/huge/data"
publish huge
for name in missing hang insecure private huge; do
    rejects "$name"
    [[ ! -e ~/.dotfiles ]]
done
git init -q --bare "$work/served/empty"
rejects empty
logged 'repository is empty'

begin "existing folder"
mkdir ~/.dotfiles
echo mine > ~/.dotfiles/file
rejects links
[[ $(cat ~/.dotfiles/file) == mine ]]

begin "submodule and earlier Git settings"
publish module file text
source=$work/source/with-module
publish with-module .gitconfig '[url "ssh://git@localhost/"]
    insteadOf = https://localhost:8443/'
git -C "$source" -c http.sslCAInfo="$work/cert" submodule --quiet add https://localhost:8443/module .module
git -C "$source" config -f .gitmodules submodule.local.path local
git -C "$source" config -f .gitmodules submodule.local.url file:///etc
publish with-module .extra text
setup with-module
[[ $(cat ~/.module/file) == text ]]
publish with-module .extra more
setup with-module
[[ $(cat ~/.extra) == more ]]

# Kasm's startup script loads ~/.bashrc and stops on any error.
begin "startup with any .bashrc"
start() {
    bash -ec 'trap "exit 7" ERR; source /opt/codeup-kasm/bin/load-bashrc.sh
        [[ $- == *e* && $- != *u* ]]; echo "ready ${VALUE:-}"' </dev/null | tail -1
}
[[ $(start) == 'ready ' ]]
for content in 'false' 'VALUE=x; false; [[ -f missing ]] && echo' 'set -u; set +e'; do
    echo "$content" > ~/.bashrc
    [[ $(start) == ready* ]]
done
echo 'VALUE=x; false' > ~/.bashrc
[[ $(start) == 'ready x' ]]
for content in 'exit 0' 'exec cat' 'exec bash'; do
    echo "$content" > ~/.bashrc
    [[ $(start) == 'ready ' ]]
done
echo "Dotfiles checks passed."
