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
[[ ! -v CODEUP_DOTFILES && ! -w /opt/codeup-kasm/bin/dotfiles.sh && ! -w /etc/xdg/autostart/codeup-dotfiles.desktop ]]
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

for invalid in CODEUP_USERNAME=root CODEUP_USERNAME=auto CODEUP_USERNAME=éve CODEUP_SUDO=yes CODEUP_SHELL=invalid CODEUP_SHELL=zsh CODEUP_SHELL=fish CODEUP_FORM_SUDO=yes CODEUP_FORM_DOTFILES=yes; do
    if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init -e "$invalid" "$image" /bin/true; then
        echo "Unexpectedly accepted $invalid" >&2
        exit 1
    fi
done

# Simulate the answers file that Kasm maps into the session.
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
chmod 755 "$work"
form() {
    local answers=$1
    shift
    printf '%s' "$answers" > "$work/form.json"
    profile -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" "$@"
}

# Answers replace the administrator's defaults. Everything outside the form is ignored.
form '{"CODEUP_USERNAME": " dev_user ", "CODEUP_SHELL": "bash", "CODEUP_OMZ_THEME": "agnoster",
    "CODEUP_GIT_NAME": "Dév \"$(id)\" User", "CODEUP_GIT_EMAIL": "--unset-all",
    "CODEUP_SUDO": "true", "CODEUP_FORM_SUDO": "true", "CODEUP_FORM_WAIT": "x", "PATH": "/tmp", "LD_PRELOAD": "/tmp/x.so"}' \
    -e CODEUP_USERNAME=admin-choice -e CODEUP_GIT_NAME=Admin <<'CHECK'
[[ $(id -un):$(id -gn):$(id -u):$(id -g) == dev_user:dev_user:1000:1000 && $CODEUP_USERNAME == dev_user ]]
[[ $(git config --system user.name) == 'Dév "$(id)" User' && $(git config --system user.email) == --unset-all ]]
[[ $CODEUP_SUDO == false && $PATH != /tmp && ! -v LD_PRELOAD && ! -v CODEUP_OMZ_THEME ]]
if sudo -n true 2>/dev/null; then exit 1; fi
CHECK

# Users can turn sudo on only when the administrator lets them choose.
form '{"CODEUP_SUDO": "true"}' --user root -e CODEUP_FORM_SUDO=true <<<'[[ $(sudo -n id -u) == 0 && $CODEUP_SUDO == true ]]'
for answers in '{"CODEUP_SUDO": "false"}' '{"CODEUP_SUDO": "yes"}' '{"CODEUP_SUDO": true}' '{"CODEUP_SUDO": "default"}' '{}' '{'; do
    form "$answers" -e CODEUP_FORM_SUDO=true <<<'if sudo -n true 2>/dev/null; then exit 1; fi'
done
form '{"CODEUP_SUDO": "false"}' -e CODEUP_SUDO=true <<<'[[ $(sudo -n id -u) == 0 ]]'

# The same switch covers dotfiles. The initializer only passes on the address.
dotfiles=https://git.example.com:8443/~dev/dot.files_1.git
form "{\"CODEUP_DOTFILES\": \"$dotfiles\"}" -e CODEUP_FORM_DOTFILES=true -e EXPECT="$dotfiles" <<<'[[ $CODEUP_DOTFILES == "$EXPECT" ]]'
form "{\"CODEUP_DOTFILES\": \"$dotfiles\", \"CODEUP_FORM_DOTFILES\": \"true\"}" <<<'[[ ! -v CODEUP_DOTFILES ]]'
form "{\"CODEUP_DOTFILES\": \"$dotfiles\"}" -e CODEUP_DOTFILES=https://example.com/team/dotfiles \
    <<<'[[ $CODEUP_DOTFILES == https://example.com/team/dotfiles ]]'
for address in http://example.com/a git://example.com/a ssh://git@example.com/a git@example.com:a/b file:///etc /etc \
    ext::sh --upload-pack=id https://token@example.com/a https://me:token@example.com/a https://example.com \
    'https://example.com/a?token=b' 'https://example.com/a#b' 'https://example.com/$(id)' 'https://example.com/a b'; do
    form "{\"CODEUP_DOTFILES\": \"$address\"}" -e CODEUP_FORM_DOTFILES=true -e CODEUP_DOTFILES=https://example.com/team/dotfiles \
        <<<'[[ $CODEUP_DOTFILES == https://example.com/team/dotfiles ]]'
done
profile -e CODEUP_DOTFILES=http://example.com/a <<<'[[ ! -v CODEUP_DOTFILES ]]'

# Real repositories, served inside a container without network access.
common=$(cd "$(dirname "$0")/../../common" && pwd)
profile -v "$common/tests:/tests:ro" -e CODEUP_USERNAME=dev <<<'exec bash /tests/dotfiles.sh'

# A saved profile whose .bashrc link lost its target must still start, without a new default profile.
docker run --rm --network none --entrypoint /bin/bash "$image" -ec '
    install -d -o 1000 -g 1000 /home/kasm-user/Desktop
    ln -s .dotfiles/.bashrc /home/kasm-user/.bashrc
    /opt/codeup-kasm/bin/codeup-init /dockerstartup/kasm_default_profile.sh bash -ec "
        cmp ~/.bashrc /home/kasm-default-profile/.bashrc
        [[ ! -L ~/.bashrc && -O ~/.bashrc && ! -e ~/.config/xfce4 ]]"'

# Kasm starts containers as UID 1000 unless run_config asks for root. Explain that in the log.
if output=$(docker run --rm --network none --user 1000 --entrypoint /opt/codeup-kasm/bin/codeup-init "$image" /bin/true 2>&1); then
    echo "Unexpectedly started without root" >&2
    exit 1
fi
[[ $output == *'set "user": "root" in Docker Run Config Override'* ]]

# Blank answers, unusable files and rejected values keep the administrator's defaults.
long=$(printf 'a%.0s' {1..300})
deep=$(printf '[%.0s' {1..50000})
for answers in '' '{' 'null' '[]' '"text"' "$deep" "$(printf '%70000s')" \
    '{"CODEUP_USERNAME": "", "CODEUP_SHELL": "default", "CODEUP_GIT_NAME": null}' \
    '{"CODEUP_USERNAME": "root", "CODEUP_SHELL": "zsh", "CODEUP_GIT_NAME": "a\nb"}' \
    '{"CODEUP_USERNAME": "admin", "CODEUP_SHELL": "/bin/sh", "CODEUP_GIT_NAME": "a\u0000b"}' \
    '{"CODEUP_USERNAME": "x;id", "CODEUP_SHELL": ["bash"], "CODEUP_GIT_NAME": "\ud800"}' \
    '{"CODEUP_USERNAME": "auto", "CODEUP_SHELL": true, "CODEUP_GIT_NAME": 5}' \
    "{\"CODEUP_USERNAME\": \"$long\", \"CODEUP_GIT_NAME\": \"$long\"}"; do
    form "$answers" -e CODEUP_USERNAME=admin-choice -e CODEUP_GIT_NAME=Admin <<'CHECK'
[[ $(id -un):$(id -gn) == admin-choice:admin-choice && $SHELL == /bin/bash && $(git config user.name) == Admin ]]
if sudo -n true 2>/dev/null; then exit 1; fi
CHECK
done

# A file that is still being copied needs the optional wait. Without one the session starts normally.
rm "$work/form.json"
(sleep 2; printf '{"CODEUP_USERNAME":' > "$work/part"; mv "$work/part" "$work/late.json"
    sleep 1; printf '{"CODEUP_USERNAME": "late"}' > "$work/part"; mv "$work/part" "$work/late.json") &
docker run --rm --network none --entrypoint /bin/bash -v "$work:/late:ro" -e CODEUP_FORM_WAIT=30 "$image" -ec '
    ln -s /late/late.json /dockerstartup/codeup_launch_form.json
    exec /opt/codeup-kasm/bin/codeup-init bash -ec "[[ \$(whoami) == late ]]"'
wait
docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init -e CODEUP_FORM_WAIT=1 "$image" \
    bash -ec '[[ $(whoami) == kasm-user ]]'
if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init -e CODEUP_FORM_WAIT=soon "$image" /bin/true; then
    echo "Unexpectedly accepted CODEUP_FORM_WAIT=soon" >&2
    exit 1
fi

# Reusing a container applies the same answers again.
printf '{"CODEUP_USERNAME": "again"}' > "$work/form.json"
container=$(docker create --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" "$image" bash -ec '[[ $(whoami) == again && $(id -u kasm-user) == 1000 ]]')
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker start -a "$container"
docker start -a "$container"
echo "Ubuntu Noble core runtime checks passed."
