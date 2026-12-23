#!/bin/bash
set -eu
apt-get update
apt-get install -y --no-install-recommends zsh
rm -rf /var/lib/apt/lists/*
install -Dm 0644 /etc/zsh/newuser.zshrc.recommended /opt/codeup-kasm/share/zsh/zshrc

# Seed after Kasm profile sync, before Zsh's new-user wizard.
cat >> /etc/zsh/zshenv <<'ZSH'

if [[ -o interactive && -o rcs && $EUID == 1000 && ${ZDOTDIR:-$HOME} == /home/kasm-user &&
      ! -e ~/.zshrc && ! -L ~/.zshrc ]]; then
    /usr/bin/cp --update=none -T /opt/codeup-kasm/share/zsh/zshrc ~/.zshrc
fi
ZSH
