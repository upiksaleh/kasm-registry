#!/bin/bash
# Zsh is a small package of Ubuntu and Debian. A session can install it too, so read only the package lists that it
# needs, and keep them here. The user may run APT at the same time.
set -eu
export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
sed 's/^Components: .*/Components: main/' "/etc/apt/sources.list.d/$ID.sources" > apt.sources
mkdir -p lists/partial cache/archives/partial
# APT's own user cannot open this folder. APT checks the signatures of what it downloads.
apt=(apt-get -o Dir::Etc::SourceList="$PWD/apt.sources" -o Dir::Etc::SourceParts=/dev/null -o Dir::State::Lists="$PWD/lists"
    -o Dir::Cache="$PWD/cache" -o APT::Architectures="$(dpkg --print-architecture)" -o APT::Sandbox::User=root
    -o Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false -o DPkg::Lock::Timeout=120)
"${apt[@]}" update
"${apt[@]}" install -y --no-install-recommends zsh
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
ZSH
