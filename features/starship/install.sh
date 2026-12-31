#!/bin/bash
set -eu
arch=$(dpkg --print-architecture)
release=starship-$(uname -m)-unknown-linux-musl
curl -fsSL --retry 3 --connect-timeout 10 \
    "https://github.com/starship/starship/releases/download/v$FEATURE_VERSION/$release.tar.gz" -o starship.tar.gz
echo "$FEATURE_SHA256  starship.tar.gz" | sha256sum -c -
tar --no-same-owner -xzf starship.tar.gz starship
install -m 0755 starship /usr/local/bin/starship
# Bash reads this before ~/.bashrc. Zsh reads the other file after ~/.zshrc, once it is installed.
mkdir -p /opt/codeup-kasm/share/shell
cat > /opt/codeup-kasm/share/shell/starship.zsh <<'ZSH'
if (( ! $+functions[prompt_starship_precmd] )); then
    # Prompts of Zsh itself, such as the one in the recommended ~/.zshrc, would come back with every command.
    for hook in ${(M)precmd_functions:#prompt_*_precmd}; do
        precmd_functions=(${precmd_functions:#$hook})
        unfunction $hook
    done
    unset hook
    eval "$(starship init zsh)"
    prompt_starship_precmd
fi
ZSH
grep -Fq 'starship init bash' /etc/bash.bashrc || echo '[[ ! -x /usr/local/bin/starship ]] || eval "$(/usr/local/bin/starship init bash)"' >> /etc/bash.bashrc
