#!/bin/bash
set -eu
rule=/etc/sudoers.d/codeup
if [[ $CODEUP_SUDO == true ]]; then
    # The user can have any name, so the rule names the numeric ID.
    echo '#1000 ALL=(ALL:ALL) NOPASSWD: ALL' > "$rule"
    chmod 0440 "$rule"
    visudo -cf "$rule"
else
    rm -f "$rule"
fi
