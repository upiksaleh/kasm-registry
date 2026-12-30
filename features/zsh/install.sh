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

# Tools such as Starship and mise add to every shell here. They start after ~/.zshrc, which would replace their prompt.
if [[ -o interactive && -o rcs ]]; then
    codeup_tools() {
        local tool
        precmd_functions=(${precmd_functions:#codeup_tools})
        for tool in /opt/codeup-kasm/share/shell/*.zsh(N); do source $tool; done
        unfunction codeup_tools
    }
    precmd_functions+=(codeup_tools)
fi
ZSH
