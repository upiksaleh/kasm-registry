#!/bin/bash
profile <<'CHECK'
codium --version
grep -q '^Exec=/usr/local/bin/codium' /usr/share/applications/*.desktop
[[ $(type -P codium) == /usr/local/bin/codium ]]
CHECK
