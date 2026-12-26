#!/bin/bash
set -eu
command -v zsh
curl -fsSL --retry 3 --connect-timeout 10 "https://codeload.github.com/$FEATURE_REPOSITORY/tar.gz/$FEATURE_VERSION" -o omz.tar.gz
echo "$FEATURE_SHA256  omz.tar.gz" | sha256sum -c -
mkdir omz
tar --no-same-owner --no-same-permissions -xzf omz.tar.gz -C omz --strip-components=1

# A persistent home may later be mounted in the plain Zsh variant.
sed -e '/^export ZSH=/i if [[ -r /opt/oh-my-zsh/oh-my-zsh.sh ]]; then' \
    -e 's|^export ZSH=.*|export ZSH="/opt/oh-my-zsh"|' \
    -e 's/^ZSH_THEME="robbyrussell"$/ZSH_THEME="${CODEUP_OMZ_THEME:-robbyrussell}"/' \
    -e "/^# zstyle ':omz:update' mode disabled/s/^# //" \
    -e '/^source .*\/oh-my-zsh\.sh$/a else\n    source /etc/zsh/newuser.zshrc.recommended\nfi' \
    omz/templates/zshrc.zsh-template > zshrc
zsh -n zshrc
grep -Fxq 'export ZSH="/opt/oh-my-zsh"' zshrc
grep -Fxq 'ZSH_THEME="${CODEUP_OMZ_THEME:-robbyrussell}"' zshrc
grep -q "^zstyle ':omz:update' mode disabled" zshrc
# A failed install can run again in the same container.
rm -rf /opt/oh-my-zsh
mv omz /opt/oh-my-zsh
install -m 0644 zshrc /opt/codeup-kasm/share/zsh/zshrc

# Most Zsh dotfiles load Oh My Zsh from the home folder. Offer this copy, unless their script installed its own.
cat >> /etc/zsh/zshenv <<'ZSH'

if [[ -o interactive && -o rcs && $EUID == 1000 && ! -e ~/.oh-my-zsh && ! -L ~/.oh-my-zsh ]] &&
    grep -qs '\.oh-my-zsh' ~/.zshrc; then
    ln -s /opt/oh-my-zsh ~/.oh-my-zsh
fi
ZSH
