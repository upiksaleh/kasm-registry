#!/bin/bash
profile <<'CHECK'
starship --version
# Terminals show it without any setup, also after the prompt of ~/.bashrc.
echo 'format = "ready> "' > prompt.toml
export STARSHIP_CONFIG=$PWD/prompt.toml TERM=xterm-256color
[[ $(bash -ic 'eval "$PROMPT_COMMAND"; echo "$PS1"' 2>/dev/null) == *ready* ]]
if [[ -x /usr/bin/zsh ]]; then
    [[ $(zsh -ic 'codeup_tools; print -P "$PROMPT"' 2>/dev/null) == *ready* ]]
fi
CHECK
