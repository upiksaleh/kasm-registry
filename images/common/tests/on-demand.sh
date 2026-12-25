#!/bin/bash
# Runs inside a container without network access. Root replaces the installers, then a session picks all of them:
# kubectl installs slowly, Helm fails and Terraform gets a changed download. The desktop user tries to interfere.
set -eu
session=/opt/codeup-kasm/session
state=/var/lib/codeup-features

if [[ $EUID == 0 ]]; then
    export CODEUP_INSTALL_KUBECTL=true CODEUP_INSTALL_HELM=true CODEUP_INSTALL_TERRAFORM=true
    cat > "$session/on_demand/kubectl.sh" <<'INSTALL'
set -eu
[[ $EUID == 0 && $HOME == /root && $PWD == "$TMPDIR" && $(stat -c %u:%a .) == 0:700 ]]
echo 'echo tool' > kubectl
sleep 3
install -m 0755 kubectl /usr/local/bin/kubectl
INSTALL
    echo 'exit 3' > "$session/on_demand/helm.sh"
    # Only an installed pick runs its session.sh, as the desktop user and before the scripts of the image.
    for pick in kubectl helm; do
        printf '%s\n' '#!/bin/bash' "echo $pick \$EUID \$(bash /usr/local/bin/kubectl) >> /tmp/started" 'exit 3' \
            > "$session/on_demand/$pick/session.sh"
        chmod 755 "$session/on_demand/$pick/session.sh"
    done
    cat > /usr/local/sbin/curl <<'CURL'
#!/bin/bash
while [[ $1 != -o ]]; do shift; done
echo changed > "$2"
CURL
    chmod 755 /usr/local/sbin/curl
    # Session scripts, such as dotfiles, find the tools ready.
    mkdir "$session/last"
    printf '%s\n' '#!/bin/bash' 'cat /tmp/started > /tmp/used' > "$session/last/session.sh"
    chmod 755 "$session/last/session.sh"
    echo last >> "$session/features.txt"
    exec /opt/codeup-kasm/bin/codeup-init bash "$0"
fi

denied() {
    if "$@" 2>/dev/null; then
        echo "Unexpectedly allowed: $*" >&2
        exit 1
    fi
}

# Nothing starts before the desktop.
sleep 2
[[ $(ls "$state") == lock ]]
/opt/codeup-kasm/bin/session.sh &
until work=$(compgen -G "$state/work.*"); do sleep 0.1; done
for folder in $work; do
    denied ls "$folder"
    denied mv "$folder" /tmp/work
done
denied touch "$state/helm.done"
denied rm -f "$state/lock"
denied touch /usr/local/bin/kubectl
denied touch "$session/on_demand/kubectl.sh"
denied touch "$session/on_demand/kubectl/session.sh"
denied pkill -f install-features.sh
[[ ! -e /tmp/used ]]
wait "$!"

[[ $(cat /tmp/used) == "kubectl 1000 tool" ]]
[[ $(cat "$state/message") == "Not installed: Helm, Terraform. See the logs in $state. Ready to use: kubectl." ]]
grep -q 'terraform.zip: FAILED' "$state/terraform.log"
[[ ! -e /usr/local/bin/terraform && ! -e /usr/local/bin/helm ]]
denied compgen -G "$state/work.*"
if sudo -n true 2>/dev/null; then exit 1; fi
