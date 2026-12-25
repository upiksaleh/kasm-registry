#!/bin/bash
off='if sudo -n true 2>/dev/null; then exit 1; fi'
profile <<<"[[ \$CODEUP_SUDO == false ]]; $off"
profile -e CODEUP_SUDO=true -e CODEUP_USERNAME=test-user <<<'[[ $(sudo -n id -u) == 0 ]]'
refuses -e CODEUP_SUDO=yes
refuses -e CODEUP_FORM_SUDO=yes

# Users can turn sudo on only when the administrator lets them choose.
form '{"CODEUP_SUDO": "true"}' --user root -e CODEUP_FORM_SUDO=true <<<'[[ $(sudo -n id -u) == 0 && $CODEUP_SUDO == true ]]'
form '{"CODEUP_SUDO": "true", "CODEUP_FORM_SUDO": "true"}' <<<"[[ \$CODEUP_SUDO == false ]]; $off"
for answers in '{"CODEUP_SUDO": "false"}' '{"CODEUP_SUDO": "yes"}' '{"CODEUP_SUDO": true}' '{"CODEUP_SUDO": "default"}' '{}' '{'; do
    form "$answers" -e CODEUP_FORM_SUDO=true <<<"$off"
done
form '{"CODEUP_SUDO": "false"}' -e CODEUP_SUDO=true <<<'[[ $(sudo -n id -u) == 0 ]]'
form '{"CODEUP_SUDO": "false"}' -e CODEUP_SUDO=true -e CODEUP_FORM_SUDO=true <<<"$off"
