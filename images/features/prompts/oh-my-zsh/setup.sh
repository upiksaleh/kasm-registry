#!/bin/bash
# deps: shells/zsh
set -eu
if [[ -z ${OMZ_REVISION:-} && -z ${OMZ_SHA256:-} ]]; then
    read -r OMZ_REVISION OMZ_SHA256 < "$(dirname "$0")/version.txt"
fi
if [[ ! ${OMZ_REVISION:-} =~ ^[0-9a-f]{40}$ || ! ${OMZ_SHA256:-} =~ ^[0-9a-f]{64}$ ]]; then
    echo "Expected both OMZ_REVISION and OMZ_SHA256 in lowercase hex." >&2
    exit 1
fi
curl -fsSL --retry 3 "https://codeload.github.com/ohmyzsh/ohmyzsh/tar.gz/$OMZ_REVISION" -o /tmp/omz.tar.gz
echo "$OMZ_SHA256  /tmp/omz.tar.gz" | sha256sum -c -
mkdir /opt/oh-my-zsh
tar --no-same-owner --no-same-permissions -xzf /tmp/omz.tar.gz -C /opt/oh-my-zsh --strip-components=1
rm /tmp/omz.tar.gz

# A persistent home may later be mounted in the plain Zsh variant.
template=/opt/codeup-kasm/share/zsh/zshrc
sed -e '/^export ZSH=/i if [[ -r /opt/oh-my-zsh/oh-my-zsh.sh ]]; then' \
    -e 's|^export ZSH=.*|export ZSH="/opt/oh-my-zsh"|' \
    -e 's/^ZSH_THEME="robbyrussell"$/ZSH_THEME="${CODEUP_OMZ_THEME:-robbyrussell}"/' \
    -e "/^# zstyle ':omz:update' mode disabled/s/^# //" \
    -e '/^source .*\/oh-my-zsh\.sh$/a else\n    source /etc/zsh/newuser.zshrc.recommended\nfi' \
    /opt/oh-my-zsh/templates/zshrc.zsh-template > "$template"
zsh -n "$template"
grep -Fxq 'export ZSH="/opt/oh-my-zsh"' "$template"
grep -Fxq 'ZSH_THEME="${CODEUP_OMZ_THEME:-robbyrussell}"' "$template"
grep -q "^zstyle ':omz:update' mode disabled" "$template"
