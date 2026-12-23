#!/bin/bash
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
workspace=${recipe##*/}
core=${1:-ubuntu-noble}
variant=${2:-zsh}
image=${3:-codeupid/kasm-$core-$workspace-$variant:local}
features=$(python3 -B "$recipe/../../resolve_features.py" "$workspace" "$core" "$variant")

docker run --rm -i --network none --hostname localhost --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -e CODEUP_OMZ_THEME=agnoster -e EXPECT_FEATURES="$features" \
    "$image" /dockerstartup/kasm_default_profile.sh /bin/bash -eu <<'CHECK'
[[ $(id -u):$(id -g) == 1000:1000 && $(whoami) == kasm-user ]]
[[ ! -e /features/order.txt && ! -e /plan ]]
[[ $(getent passwd 1000) == *:/home/kasm-user:"$SHELL" && $CODEUP_SHELL == "${SHELL##*/}" ]]
for program in xfce4-terminal git ssh curl; do command -v "$program"; done

if grep -qx shells/fish <<< "$EXPECT_FEATURES"; then
    fish -c 'test "$USER" = kasm-user && test (id -u) = 1000'
else
    [[ ! -x /usr/bin/fish ]]
fi
if ! grep -qx shells/zsh <<< "$EXPECT_FEATURES"; then
    [[ ! -x /usr/bin/zsh && ! -e /opt/oh-my-zsh ]]
    if [[ -x /usr/bin/fish ]]; then
        [[ $SHELL == /usr/bin/fish ]]
    else
        [[ $SHELL == /bin/bash ]]
    fi
    exit 0
fi

[[ $SHELL == /usr/bin/zsh && ! -w /opt/codeup-kasm/share/zsh/zshrc ]]
[[ $(grep -c '/opt/codeup-kasm/share/zsh/zshrc' /etc/zsh/zshenv) == 1 ]]
[[ ! -e ~/.zshrc ]]
zsh -c true
[[ ! -e ~/.zshrc ]]
TERM=xterm timeout 15 script -qec 'zsh -i' /tmp/terminal.log <<< 'exit' >/dev/null
if grep -q zsh-newuser-install /tmp/terminal.log; then exit 1; fi
[[ -O ~/.zshrc && -w ~/.zshrc ]]
cmp ~/.zshrc /opt/codeup-kasm/share/zsh/zshrc
if grep -qx prompts/oh-my-zsh <<< "$EXPECT_FEATURES"; then
    zsh -ic '[[ $ZSH == /opt/oh-my-zsh && $ZSH_THEME == agnoster && -w $ZSH_CACHE_DIR ]] &&
        zstyle -m ":omz:update" mode disabled && typeset -f git_current_branch >/dev/null'
    env -u CODEUP_OMZ_THEME zsh -ic '[[ $ZSH_THEME == robbyrussell ]]'
else
    [[ ! -e /opt/oh-my-zsh ]]
    cmp ~/.zshrc /etc/zsh/newuser.zshrc.recommended
    zsh -ic '[[ $HISTSIZE == 1000 && $SAVEHIST == 1000 && -z ${ZSH:-} ]] && typeset -f compinit >/dev/null'
fi
echo 'profile_marker=kept' > ~/.zshrc
rm ~/.bashrc
/dockerstartup/kasm_default_profile.sh zsh -ic '[[ $profile_marker == kept ]]'
rm ~/.zshrc
ln -s .missing ~/.zshrc
zsh -ic '[[ -L ~/.zshrc && ! -e ~/.missing ]]'
CHECK

docker run --rm -i --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -e CODEUP_SHELL=bash -e CODEUP_OMZ_THEME=agnoster "$image" bash -eu <<'CHECK'
[[ $SHELL == /bin/bash && $(getent passwd 1000) == *:/bin/bash ]]
if [[ -f /opt/oh-my-zsh/oh-my-zsh.sh ]]; then
    zsh -ic '[[ $ZSH_THEME == agnoster ]]'
else
    [[ ! -v CODEUP_OMZ_THEME ]]
fi
CHECK

if grep -qx prompts/oh-my-zsh <<< "$features"; then
    # Hide the framework to test a persisted OMZ profile on plain Zsh.
    docker run --rm -i --network none --tmpfs /opt/oh-my-zsh \
        --entrypoint /opt/codeup-kasm/bin/codeup-init "$image" bash -eu <<'CHECK'
cp /opt/codeup-kasm/share/zsh/zshrc ~/.zshrc
echo 'profile_marker=kept' >> ~/.zshrc
zsh -ic '[[ $profile_marker == kept && $SAVEHIST == 1000 && -z ${ZSH:-} ]]'
CHECK
    if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
        -e CODEUP_OMZ_THEME=../bad "$image" /bin/true; then
        echo "Unexpectedly accepted invalid theme" >&2
        exit 1
    fi
fi
echo "$image runtime checks passed."
