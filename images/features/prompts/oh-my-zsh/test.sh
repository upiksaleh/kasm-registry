#!/bin/bash
profile -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
zsh -ic '[[ $ZSH == /opt/oh-my-zsh && $ZSH_THEME == agnoster && -w $ZSH_CACHE_DIR ]] &&
    zstyle -m ":omz:update" mode disabled && typeset -f git_current_branch >/dev/null'
env -u CODEUP_OMZ_THEME zsh -ic '[[ $ZSH_THEME == robbyrussell ]]'
CHECK
profile -e CODEUP_SHELL=bash -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ $SHELL == /bin/bash ]]
zsh -ic '[[ $ZSH_THEME == agnoster ]]'
CHECK
# Hide the framework to simulate a persisted profile switching to plain Zsh.
profile --tmpfs /opt/oh-my-zsh -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ ! -v CODEUP_OMZ_THEME ]]
cp /opt/codeup-kasm/share/zsh/zshrc ~/.zshrc
echo 'profile_marker=kept' >> ~/.zshrc
zsh -ic '[[ $profile_marker == kept && $SAVEHIST == 1000 && -z ${ZSH:-} ]]'
CHECK
if docker run --rm --network none --entrypoint /opt/codeup-kasm/bin/codeup-init \
    -e CODEUP_OMZ_THEME=../bad "$image" /bin/true; then
    echo "Unexpectedly accepted invalid theme" >&2
    exit 1
fi
