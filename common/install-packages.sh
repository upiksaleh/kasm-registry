#!/bin/bash
# Install packages of Ubuntu or Debian for an install.sh, in an image or in a session. Usage: install-packages.sh <package>...
# A package can also be the path of a .deb file. For the repository of a maker, the current folder has extra.sources, and
# extra.preferences if its packages must win over those of the distribution.
# The features of a session wait for each other here, because APT cannot run twice at the same time, and share the package lists.
set -eu
export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
folder=$PWD/apt
mkdir -p "$folder"
lock=$folder/lock
if [[ -e /var/lib/codeup-features/lock ]]; then
    lock=/var/lib/codeup-features/apt.lock
    # With a repository of its own, a feature needs lists of its own.
    [[ -e extra.sources ]] || folder=/var/lib/codeup-features/apt
fi
exec 8> "$lock"
flock 8
mkdir -p "$folder"/lists/partial "$folder"/cache/archives/partial

# Read only what is needed. Debian has everything in main. Ubuntu keeps most tools in universe.
components=main
[[ $ID != ubuntu ]] || components="main universe"
sed "s/^Components: .*/Components: $components/" "/etc/apt/sources.list.d/$ID.sources" > "$folder/apt.sources"
[[ ! -e extra.sources ]] || { echo; cat extra.sources; } >> "$folder/apt.sources"
# APT's own user cannot open this folder. APT checks the signatures of what it downloads. The user may run APT at the same time.
apt=(apt-get -o Dir::Etc::SourceList="$folder/apt.sources" -o Dir::Etc::SourceParts=/dev/null -o Dir::State::Lists="$folder/lists"
    -o Dir::Cache="$folder/cache" -o APT::Sandbox::User=root
    -o Dir::Etc::Preferences="$PWD/extra.preferences" -o Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false -o DPkg::Lock::Timeout=300)
# Compilers can bring a newer C library, whose update would build every locale of Kasm's images again for two minutes. Those
# that exist keep working.
mkdir -p "$folder/bin"
ln -sf /bin/true "$folder/bin/locale-gen"
apt+=(-o DPkg::Path="$folder/bin:/usr/sbin:/usr/bin:/sbin:/bin")
install() {
    if [[ ! -e $folder/updated-$1 ]]; then
        "${apt[@]}" -o APT::Architectures="$1" -o APT::Update::Error-Mode=any update 8>&- || return
        touch "$folder/updated-$1"
    fi
    "${apt[@]}" -o APT::Architectures="$1" install -y --no-install-recommends "${@:2}" 8>&-
}

arch=$(dpkg --print-architecture)
# Kasm's images on AMD64 also have some libraries for i386. A new version of such a library needs both, but their package
# lists take as long again, so read them only if the packages cannot be installed without.
others=$(dpkg-query -W -f '${Architecture}\n' | grep -vxE "all|$arch" | sort -u | paste -sd,)
install "$arch" "$@" || { [[ -n $others ]] && install "$arch,$others" "$@"; }
"${apt[@]}" clean 8>&-
