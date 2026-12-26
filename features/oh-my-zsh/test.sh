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
# A saved profile with the defaults of plain Zsh gets those of Oh My Zsh. A changed one stays.
profile <<'CHECK'
cp /etc/zsh/newuser.zshrc.recommended ~/.zshrc
zsh -ic '[[ $ZSH == /opt/oh-my-zsh ]]'
cp /etc/zsh/newuser.zshrc.recommended ~/.zshrc
echo 'profile_marker=kept' >> ~/.zshrc
zsh -ic '[[ $profile_marker == kept && -z ${ZSH:-} ]]'
CHECK
# Hide the framework to simulate a persisted profile switching to plain Zsh. A session that installs Oh My Zsh has no such image.
if grep -qx oh-my-zsh <<< "$features"; then
docker run --rm -i --network none --tmpfs /opt/oh-my-zsh --user 1000 -e CODEUP_OMZ_THEME=agnoster \
    --entrypoint /dockerstartup/kasm_default_profile.sh "$image" bash -eu <<'CHECK'
cp /opt/codeup-kasm/share/zsh/zshrc ~/.zshrc
echo 'profile_marker=kept' >> ~/.zshrc
zsh -ic '[[ $profile_marker == kept && $SAVEHIST == 1000 && -z ${ZSH:-} ]]'
CHECK
refuses -e CODEUP_OMZ_THEME=../bad
refuses -e CODEUP_OMZ_THEME=missing
fi

# Dotfiles that load Oh My Zsh from the home folder get the bundled copy.
profile <<'CHECK'
mkdir ~/.dotfiles
cd ~/.dotfiles
printf '%s\n' 'export ZSH="$HOME/.oh-my-zsh"' 'ZSH_THEME=ys' 'plugins=(git)' 'source $ZSH/oh-my-zsh.sh' > .zshrc
git init -q
git add .zshrc
git -c user.name=Test -c user.email=test@example.com commit -qm dotfiles
git remote add origin https://localhost:9/dotfiles
CODEUP_DOTFILES=https://localhost:9/dotfiles /opt/codeup-kasm/bin/session.sh
[[ -L ~/.zshrc && ! -e ~/.oh-my-zsh ]]
zsh -ic '[[ $ZSH_THEME == ys && -w $ZSH_CACHE_DIR ]] && typeset -f git_current_branch >/dev/null'
[[ $(readlink ~/.oh-my-zsh) == /opt/oh-my-zsh ]]
CHECK

# Users can pick an installed theme and shell in the launch form.
form '{"CODEUP_OMZ_THEME": "bira", "CODEUP_SHELL": "bash"}' -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ $SHELL == /bin/bash && $CODEUP_OMZ_THEME == bira ]]
zsh -ic '[[ $ZSH_THEME == bira ]]'
CHECK
grep -qx oh-my-zsh <<< "$features" || return 0
for answers in '{"CODEUP_OMZ_THEME": "../../etc/passwd", "CODEUP_SHELL": "missing"}' \
    '{"CODEUP_OMZ_THEME": "missing"}' '{"CODEUP_OMZ_THEME": "default", "CODEUP_SHELL": "default"}'; do
    form "$answers" -e CODEUP_SHELL=zsh -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ $SHELL == /usr/bin/zsh && $CODEUP_OMZ_THEME == agnoster ]]
CHECK
done
