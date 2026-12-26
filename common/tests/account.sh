#!/bin/bash
# Check the account setup, the launch form and the session scripts. Usage: account.sh <image>
set -euo pipefail
image=${1:?Pass the image to test}

root=$(cd "$(dirname "$0")/../.." && pwd)
source "$root/common/tests/helpers.sh"

profile <<'CHECK'
[[ $(id -u):$(id -g) == 1000:1000 && $(whoami) == kasm-user ]]
for path in /opt /opt/codeup-kasm /opt/codeup-kasm/bin /opt/codeup-kasm/bin/codeup-init; do
    [[ -x $path && ! -w $path && $(stat -c %u "$path") == 0 ]]
done
# KasmOS has KDE Plasma. features/kasmos checks its shortcut.
[[ ${START_DE:-} == kde5 ]] ||
    grep -q 'exo-open --launch TerminalEmulator' "$HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
[[ $SHELL == /bin/bash && -f $HOME/.bashrc ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:/bin/bash ]]
[[ ! -x /usr/bin/zsh && ! -x /usr/bin/fish && ! -e /opt/oh-my-zsh ]]
for path in /opt/codeup-kasm/session/{,features.txt,settings.json,sudo/start.sh} /etc/xdg/autostart/codeup-session.desktop; do
    [[ -e $path && ! -w $path && $(stat -c %u "$path") == 0 ]]
done
CHECK

profile -e CODEUP_USERNAME=test-user -e TZ=Asia/Makassar <<'CHECK'
[[ $(id -un):$(id -gn) == test-user:test-user && $(id -u):$(id -g) == 1000:1000 ]]
[[ $USER == test-user && $LOGNAME == test-user && $HOME == /home/kasm-user ]]
source ~/.bashrc
[[ ${PS1@P} == "test-user:"* ]]
[[ $(date +%z) == +0800 ]]
CHECK

profile -e CODEUP_USERNAME=auto -e KASM_USER=Dev.User@example.com -e CODEUP_SHELL=auto -e LC_ALL=en_US.UTF-8 <<'CHECK'
[[ $(whoami) == dev_user && $SHELL == /bin/bash && $CODEUP_SHELL == bash ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:/bin/bash ]]
[[ $LC_ALL == en_US.UTF-8 ]]
source ~/.bashrc
[[ ${PS1@P} == "dev_user:"* ]]
CHECK

for invalid in CODEUP_USERNAME=root CODEUP_USERNAME=auto CODEUP_USERNAME=éve CODEUP_SHELL=invalid CODEUP_SHELL=zsh \
    CODEUP_SHELL=../bin/bash CODEUP_SHELL=id CODEUP_FORM_WAIT=soon; do
    refuses -e "$invalid"
done

# Answers replace the administrator's defaults. Everything outside the form is ignored.
form '{"CODEUP_USERNAME": " dev_user ", "CODEUP_SHELL": "bash", "CODEUP_OMZ_THEME": "agnoster",
    "CODEUP_GIT_NAME": "Dév \"$(id)\" User", "CODEUP_GIT_EMAIL": "--unset-all",
    "CODEUP_SUDO": "true", "CODEUP_FORM_SUDO": "true", "CODEUP_FORM_WAIT": "x", "PATH": "/tmp", "LD_PRELOAD": "/tmp/x.so"}' \
    -e CODEUP_USERNAME=admin-choice -e CODEUP_GIT_NAME=Admin <<'CHECK'
[[ $(id -un):$(id -gn):$(id -u):$(id -g) == dev_user:dev_user:1000:1000 && $CODEUP_USERNAME == dev_user ]]
[[ $(git config --system user.name) == 'Dév "$(id)" User' && $(git config --system user.email) == --unset-all ]]
[[ $CODEUP_SUDO == false && $PATH != /tmp && ! -v LD_PRELOAD ]]
if sudo -n true 2>/dev/null; then exit 1; fi
CHECK

# A saved profile whose .bashrc link lost its target must still start, without a new default profile.
docker run --rm --network none --entrypoint /bin/bash "$image" -ec '
    install -d -o 1000 -g 1000 /home/kasm-user/Desktop
    ln -s .dotfiles/.bashrc /home/kasm-user/.bashrc
    /opt/codeup-kasm/bin/codeup-init /dockerstartup/kasm_default_profile.sh bash -ec "
        cmp ~/.bashrc /home/kasm-default-profile/.bashrc
        [[ ! -L ~/.bashrc && -O ~/.bashrc && ! -e ~/.config ]]"'

# Kasm starts containers as UID 1000 unless run_config asks for root. Explain that in the log.
if output=$(docker run --rm --network none --user 1000 --entrypoint /opt/codeup-kasm/bin/codeup-init "$image" /bin/true 2>&1); then
    echo "Unexpectedly started without root" >&2
    exit 1
fi
[[ $output == *'set "user": "root" in Docker Run Config Override'* ]]

# Blank answers, unusable files and rejected values keep the administrator's defaults.
long=$(printf 'a%.0s' {1..1100})
deep=$(printf '[%.0s' {1..50000})
# Ubuntu has such a rule. Debian does not.
echo '%admin ALL=(ALL) ALL' > "$work/rule"
for answers in '' '{' 'null' '[]' '"text"' "$deep" "$(printf '%70000s')" \
    '{"CODEUP_USERNAME": "", "CODEUP_SHELL": "default", "CODEUP_GIT_NAME": null}' \
    '{"CODEUP_USERNAME": "root", "CODEUP_SHELL": "zsh", "CODEUP_GIT_NAME": "a\nb"}' \
    '{"CODEUP_USERNAME": "admin", "CODEUP_SHELL": "/bin/sh", "CODEUP_GIT_NAME": "a\u0000b"}' \
    '{"CODEUP_USERNAME": "x;id", "CODEUP_SHELL": "id", "CODEUP_GIT_NAME": 5}' \
    '{"CODEUP_USERNAME": "x\nid", "CODEUP_SHELL": ["bash"], "CODEUP_GIT_NAME": "\ud800"}' \
    '{"CODEUP_USERNAME": "auto", "CODEUP_SHELL": true, "CODEUP_GIT_NAME": 5}' \
    "{\"CODEUP_USERNAME\": \"$long\", \"CODEUP_GIT_NAME\": \"$long\"}"; do
    form "$answers" -v "$work/rule:/etc/sudoers.d/rule:ro" -e CODEUP_USERNAME=admin-choice -e CODEUP_GIT_NAME=Admin <<'CHECK'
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

# Reusing a container applies the same answers again.
printf '{"CODEUP_USERNAME": "again"}' > "$work/form.json"
container=$(docker create --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -v "$work/form.json:/dockerstartup/codeup_launch_form.json:ro" "$image" bash -ec '[[ $(whoami) == again && $(id -u kasm-user) == 1000 ]]')
trap 'docker rm -f "$container" >/dev/null; rm -rf "$work"' EXIT
docker start -a "$container"
docker start -a "$container"

# A failing start.sh stops the session. A failing session.sh does not stop the ones after it.
docker run --rm --network none --entrypoint /bin/bash "$image" -ec '
    cd /opt/codeup-kasm/session
    mkdir first second
    printf "%s\n" "#!/bin/bash" "id -u >> /tmp/first" "exit 3" > first/session.sh
    printf "%s\n" "#!/bin/bash" "cat /tmp/first > /tmp/second" > second/session.sh
    chmod +x */session.sh
    printf "%s\n" first none second >> features.txt
    /opt/codeup-kasm/bin/codeup-init /opt/codeup-kasm/bin/session.sh
    [[ $(cat /tmp/second) == 1000 ]]
    cp first/session.sh first/start.sh
    if /opt/codeup-kasm/bin/codeup-init touch /tmp/started; then exit 1; fi
    [[ ! -e /tmp/started ]]'

# Nothing is installed unless the workspace or its user asks for it, and users can only ask when the administrator lets them.
nothing='[[ ! -e /var/lib/codeup-features && ! -x /usr/local/bin/kubectl ]]'
profile <<<"[[ \$CODEUP_INSTALL_KUBECTL == false ]]; $nothing"
form '{"CODEUP_INSTALL_KUBECTL": "true", "CODEUP_FORM_INSTALL_KUBECTL": "true", "CODEUP_INSTALL_MISSING": "true"}' <<<"$nothing"
for answer in false default yes '../../../tmp/x' '$(id)'; do
    form "{\"CODEUP_INSTALL_KUBECTL\": \"$answer\"}" -e CODEUP_FORM_INSTALL_KUBECTL=true <<<"$nothing"
done
refuses -e CODEUP_INSTALL_KUBECTL=yes
refuses -e CODEUP_FORM_INSTALL_KUBECTL=yes

# Without a network, the other session scripts still run and the user can see what went wrong.
form '{"CODEUP_INSTALL_KUBECTL": "true"}' -e CODEUP_FORM_INSTALL_KUBECTL=true -e CODEUP_DOTFILES=https://localhost:9/dotfiles <<'CHECK'
/opt/codeup-kasm/bin/session.sh
[[ $(cat /var/lib/codeup-features/message) == "Not installed: kubectl. See the logs in /var/lib/codeup-features." ]]
grep -q 'Could not resolve host' /var/lib/codeup-features/kubectl.log
[[ ! -e /usr/local/bin/kubectl ]]
grep -q 'could not be downloaded' ~/.dotfiles.log
CHECK
docker run --rm --network none -v "$root/common/tests:/tests:ro" --entrypoint /bin/bash "$image" /tests/on-demand.sh

# The shell can be one that the session installs, if the administrator allows it. Without a network it stays Bash.
closed='[[ $SHELL == /bin/bash && $CODEUP_SHELL == bash && ! -e /var/lib/codeup-features ]]'
form '{"CODEUP_SHELL": "zsh"}' <<<"$closed"
form '{"CODEUP_SHELL": "oh-my-zsh", "CODEUP_FORM_INSTALL_OH_MY_ZSH": "true"}' -e CODEUP_FORM_INSTALL_ZSH=true <<<"$closed"
form '{"CODEUP_SHELL": "bash"}' -e CODEUP_FORM_INSTALL_ZSH=true <<<"$closed"
refuses -e CODEUP_SHELL=oh-my-zsh -e CODEUP_FORM_INSTALL_OH_MY_ZSH=true
waits='[[ $SHELL == /opt/codeup-kasm/shell/zsh && $(getent passwd 1000) == *:"$SHELL" && $CODEUP_SHELL == zsh ]]'
form '{"CODEUP_SHELL": "zsh"}' -e CODEUP_FORM_INSTALL_ZSH=true <<<"$waits"
form '{"CODEUP_SHELL": "default"}' -e CODEUP_INSTALL_OH_MY_ZSH=true <<<"$waits"
form '{"CODEUP_SHELL": "bash"}' -e CODEUP_INSTALL_ZSH=true <<<'[[ $SHELL == /bin/bash && ! -e /var/lib/codeup-features/shell ]]'
form '{"CODEUP_SHELL": "oh-my-zsh", "CODEUP_USERNAME": "dev"}' -e CODEUP_FORM_INSTALL_OH_MY_ZSH=true <<'CHECK'
/opt/codeup-kasm/bin/session.sh
[[ $(cat /var/lib/codeup-features/message) == "Not installed: Zsh, Oh My Zsh. See the logs in /var/lib/codeup-features." ]]
[[ $(getent passwd dev) == *:/bin/bash && $(getent passwd kasm-user) == *:/bin/bash ]]
[[ $("$SHELL" -c 'echo $SHELL') == /bin/bash ]]
CHECK
docker run --rm --network none -v "$root/common/tests:/tests:ro" --entrypoint /bin/bash "$image" /tests/waiting-shell.sh

# Reusing a container keeps the tools and retries what failed.
docker run --rm --network none --entrypoint /bin/bash -e CODEUP_INSTALL_KUBECTL=true -e CODEUP_INSTALL_HELM=true "$image" -ec '
    cd /opt/codeup-kasm/session/on_demand
    echo "echo run >> /var/kubectl" > kubectl.sh
    echo "echo run >> /var/helm; [[ \$(wc -l < /var/helm) == 2 ]]" > helm.sh
    for run in 1 2 3; do /opt/codeup-kasm/bin/codeup-init /opt/codeup-kasm/bin/session.sh; done
    [[ $(wc -l < /var/kubectl) == 1 && $(wc -l < /var/helm) == 2 ]]'

echo "$image account checks passed."
