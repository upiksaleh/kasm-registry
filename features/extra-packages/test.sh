#!/bin/bash
# Commas and spaces separate the names.
profile -e CODEUP_EXTRA_PACKAGES="cowsay, figlet" <<'CHECK'
[[ $(/usr/games/cowsay ready) == *ready* && -n $(figlet ready) ]]

# Users can name packages only if the administrator lets them choose. Options, versions and files are no names.
answer() {
    printf '{"CODEUP_EXTRA_PACKAGES": "%s"}' "$1" > form.json
    env -u CODEUP_EXTRA_PACKAGES "${@:2}" python3 -I /opt/codeup-kasm/bin/settings.py /opt/codeup-kasm/session/settings.json form.json 0 2>/dev/null |
        tr '\0' '\n' | grep -A1 '^CODEUP_EXTRA_PACKAGES$' | tail -1
}
cd "$(mktemp -d)"
choose=CODEUP_FORM_INSTALL_EXTRA_PACKAGES
[[ $(answer 'gimp g++ python3.12' "$choose=true") == 'gimp g++ python3.12' ]]
[[ $(answer 'gimp' "$choose=false" CODEUP_EXTRA_PACKAGES=nano) == nano ]]
for names in '-y' 'nano --allow-unauthenticated' 'nano-' 'nano=1.0' 'nano/noble' 'nano:i386' './nano.deb' '?installed' 'nano;id' 'Nano'; do
    [[ -z $(answer "$names" "$choose=true") ]]
done
CHECK
