#!/bin/bash
profile -e CODEUP_SHELL=zsh <<'CHECK'
[[ $SHELL == /usr/bin/zsh && ! -w /opt/codeup-kasm/share/zsh/zshrc ]]
[[ $(grep -c 'cp -T /opt/codeup-kasm/share/zsh/zshrc' /etc/zsh/zshenv) == 1 ]]
[[ ! -e ~/.zshrc ]]
zsh -c true
[[ ! -e ~/.zshrc ]]
TERM=xterm timeout 15 script -qec 'zsh -i' /tmp/terminal.log <<< 'exit' >/dev/null
if grep -q zsh-newuser-install /tmp/terminal.log; then exit 1; fi
[[ -O ~/.zshrc && -w ~/.zshrc ]]
cmp ~/.zshrc /opt/codeup-kasm/share/zsh/zshrc
if ! grep -qx oh-my-zsh <<< "$EXPECT_FEATURES"; then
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
