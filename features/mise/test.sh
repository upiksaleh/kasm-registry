#!/bin/bash
profile <<'CHECK'
mise --version
# New terminals use the settings of the folder.
printf '[env]\nGREETING = "hello"\n' > mise.toml
mise trust
[[ $(mise exec -- printenv GREETING) == hello ]]
[[ $(bash -ic 'eval "$PROMPT_COMMAND"; echo "$GREETING"' 2>/dev/null) == *hello* ]]
if [[ -x /usr/bin/zsh ]]; then
    [[ $(zsh -ic 'codeup_tools; echo "$GREETING"' 2>/dev/null) == *hello* ]]
fi
CHECK
