#!/bin/bash
set -euo pipefail
image=${1:-codeupid/kasm-core-ubuntu-noble:local}

# Run the real account and profile setup, then test without starting network services.
profile() {
    docker run --rm -i --network none --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init \
        "$@" "$image" /dockerstartup/kasm_default_profile.sh /bin/bash -eu
}

profile <<'CHECK'
[[ $(id -u):$(id -g) == 1000:1000 && $(whoami) == kasm-user ]]
for path in /opt /opt/codeup-kasm /opt/codeup-kasm/bin /opt/codeup-kasm/bin/codeup-init; do
    [[ -x $path && ! -w $path && $(stat -c %u "$path") == 0 ]]
done
source /etc/os-release
[[ $ID == ubuntu && $VERSION_CODENAME == noble ]]
command -v xfce4-terminal
grep -q 'exo-open --launch TerminalEmulator' "$HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
[[ $SHELL == /bin/bash && -f $HOME/.bashrc ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:/bin/bash ]]
[[ ! -x /usr/bin/zsh && ! -x /usr/bin/fish && ! -e /opt/oh-my-zsh ]]
if sudo -n true 2>/dev/null; then exit 1; fi
CHECK

profile -e CODEUP_USERNAME=test-user -e CODEUP_SUDO=true \
    -e CODEUP_GIT_NAME="Dev User" -e CODEUP_GIT_EMAIL=dev@example.com -e TZ=Asia/Makassar <<'CHECK'
[[ $(id -un):$(id -gn) == test-user:test-user && $(id -u):$(id -g) == 1000:1000 ]]
[[ $USER == test-user && $LOGNAME == test-user && $HOME == /home/kasm-user ]]
source ~/.bashrc
[[ ${PS1@P} == "test-user:"* ]]
[[ $(sudo -n id -u) == 0 && $(date +%z) == +0800 ]]
[[ $(git config user.name) == "Dev User" && $(git config user.email) == dev@example.com ]]
CHECK

profile -e CODEUP_USERNAME=auto -e KASM_USER=Dev.User@example.com -e CODEUP_SHELL=auto -e LC_ALL=en_US.UTF-8 <<'CHECK'
[[ $(whoami) == dev_user && $SHELL == /bin/bash && $CODEUP_SHELL == bash ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:/bin/bash ]]
[[ $LC_ALL == en_US.UTF-8 ]]
source ~/.bashrc
[[ ${PS1@P} == "dev_user:"* ]]
CHECK

for invalid in CODEUP_USERNAME=root CODEUP_USERNAME=auto CODEUP_USERNAME=éve CODEUP_SUDO=yes CODEUP_SHELL=invalid CODEUP_SHELL=zsh CODEUP_SHELL=fish; do
    if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init -e "$invalid" "$image" /bin/true; then
        echo "Unexpectedly accepted $invalid" >&2
        exit 1
    fi
done
echo "Ubuntu Noble core runtime checks passed."
