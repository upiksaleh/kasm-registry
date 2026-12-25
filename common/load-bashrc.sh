# Kasm's vnc_startup.sh stops the session when ~/.bashrc fails, exits or replaces the shell.
# Try the file in a separate shell first, because dotfiles can put anything there.
codeup_status=0
timeout -k 5 20 bash -c 'source ~/.bashrc; exit 42' </dev/null &>/dev/null || codeup_status=$?
if [[ $codeup_status == 42 ]]; then
    source ~/.bashrc || true
    set -e +u +o pipefail
else
    echo "codeup-init: Skipped ~/.bashrc during startup because it does not finish in a script."
fi
unset codeup_status
