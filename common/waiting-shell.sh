#!/bin/bash
# The login shell of a session that still installs its shell. /opt/codeup-kasm/shell/zsh links here, and
# install-features.sh removes the file below once Zsh is ready or could not be installed.
waiting=/var/lib/codeup-features/shell
name=${0##*/}

# Only a terminal waits. A program that runs a command with this shell gets Bash until then.
if [[ -e $waiting && -t 0 && ! "$*" =~ [^-il\ ] ]]; then
    echo "Installing ${name^} for this session. Press Ctrl+C to use Bash now."
    trap 'stop=true' INT
    # The installer holds this lock while it runs, so nobody waits for one that is gone.
    while [[ -e $waiting && -z ${stop:-} ]] && ! flock -ns "${waiting%/*}/lock" true; do sleep 0.2; done
    trap - INT
    if [[ -z ${stop:-} && ! -x /usr/bin/$name ]]; then
        echo "${name^} could not be installed, so this is Bash. See the logs in ${waiting%/*}."
    fi
fi
export SHELL=/usr/bin/$name
[[ ! -e $waiting && -x $SHELL ]] || export SHELL=/bin/bash
exec "$SHELL" "$@"
