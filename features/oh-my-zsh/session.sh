#!/bin/bash
# Most Zsh dotfiles load Oh My Zsh from the home folder. Offer the bundled copy.
if [[ ! -e ~/.oh-my-zsh && ! -L ~/.oh-my-zsh ]] && grep -qs '\.oh-my-zsh' ~/.zshrc; then
    ln -s /opt/oh-my-zsh ~/.oh-my-zsh
fi
