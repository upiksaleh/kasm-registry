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

# Dotfiles that load Oh My Zsh from the home folder get the bundled copy.
profile <<'CHECK'
mkdir ~/.dotfiles
cd ~/.dotfiles
printf '%s\n' 'export ZSH="$HOME/.oh-my-zsh"' 'ZSH_THEME=ys' 'plugins=(git)' 'source $ZSH/oh-my-zsh.sh' > .zshrc
git init -q
git add .zshrc
git -c user.name=Test -c user.email=test@example.com commit -qm dotfiles
git remote add origin https://localhost:9/dotfiles
CODEUP_DOTFILES=https://localhost:9/dotfiles /opt/codeup-kasm/bin/dotfiles.sh
[[ -L ~/.zshrc && $(readlink ~/.oh-my-zsh) == /opt/oh-my-zsh ]]
zsh -ic '[[ $ZSH_THEME == ys && -w $ZSH_CACHE_DIR ]] && typeset -f git_current_branch >/dev/null'
CHECK

# Users can pick an installed theme and shell in the launch form.
answers=$(mktemp)
trap 'rm -f "$answers"' EXIT
chmod 644 "$answers"
echo '{"CODEUP_OMZ_THEME": "bira", "CODEUP_SHELL": "bash"}' > "$answers"
profile -v "$answers:/dockerstartup/codeup_launch_form.json:ro" -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ $SHELL == /bin/bash && $CODEUP_OMZ_THEME == bira ]]
zsh -ic '[[ $ZSH_THEME == bira ]]'
CHECK
echo '{"CODEUP_OMZ_THEME": "../../etc/passwd", "CODEUP_SHELL": "fish"}' > "$answers"
profile -v "$answers:/dockerstartup/codeup_launch_form.json:ro" -e CODEUP_OMZ_THEME=agnoster <<'CHECK'
[[ $SHELL == /usr/bin/zsh && $CODEUP_OMZ_THEME == agnoster ]]
CHECK
