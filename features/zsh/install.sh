#!/bin/bash
set -eu
/opt/codeup-kasm/bin/install-packages.sh zsh
install -Dm 0644 /etc/zsh/newuser.zshrc.recommended /opt/codeup-kasm/share/zsh/zshrc

# Seed after Kasm profile sync, before Zsh's new-user wizard. A saved profile that still has Zsh's own defaults
# moves on to those of Oh My Zsh when the session has it.
cat >> /etc/zsh/zshenv <<'ZSH'

if [[ -o interactive && -o rcs && $EUID == 1000 && ${ZDOTDIR:-$HOME} == /home/kasm-user && ! -L ~/.zshrc ]]; then
    if [[ ! -e ~/.zshrc ]] || { cmp -s ~/.zshrc /etc/zsh/newuser.zshrc.recommended &&
        ! cmp -s ~/.zshrc /opt/codeup-kasm/share/zsh/zshrc }; then
        /usr/bin/cp -T /opt/codeup-kasm/share/zsh/zshrc ~/.zshrc
    fi
fi
ZSH
