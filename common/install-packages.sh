#!/bin/bash
# Install packages of Ubuntu or Debian for an install.sh, in an image or in a session. Usage: install-packages.sh <package>...
# The features of a session wait for each other here, because APT cannot run twice at the same time, and share the package lists.
set -eu
export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
folder=$PWD/apt
[[ ! -e /var/lib/codeup-features/lock ]] || folder=/var/lib/codeup-features/apt
mkdir -p "$folder"/lists/partial "$folder"/cache/archives/partial
exec 8> "$folder/lock"
flock 8

# Read only what is needed. Debian has everything in main. Ubuntu keeps most tools in universe.
components=main
[[ $ID != ubuntu ]] || components="main universe"
sed "s/^Components: .*/Components: $components/" "/etc/apt/sources.list.d/$ID.sources" > "$folder/apt.sources"
# APT's own user cannot open this folder. APT checks the signatures of what it downloads. The user may run APT at the same time.
apt=(apt-get -o Dir::Etc::SourceList="$folder/apt.sources" -o Dir::Etc::SourceParts=/dev/null -o Dir::State::Lists="$folder/lists"
    -o Dir::Cache="$folder/cache" -o APT::Architectures="$(dpkg --print-architecture)" -o APT::Sandbox::User=root
    -o Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false -o DPkg::Lock::Timeout=300)
if [[ ! -e $folder/updated ]]; then
    "${apt[@]}" -o APT::Update::Error-Mode=any update 8>&-
    touch "$folder/updated"
fi
"${apt[@]}" install -y --no-install-recommends "$@" 8>&-
"${apt[@]}" clean 8>&-
