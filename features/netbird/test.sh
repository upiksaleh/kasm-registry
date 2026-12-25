#!/bin/bash
# The service runs without root and waits for a sign-in.
profile <<'CHECK'
/opt/codeup-kasm/bin/session.sh
status=
for _ in {1..50}; do
    status=$(timeout 5 netbird status 2>&1) && [[ $status == *NeedsLogin* ]] && break
    sleep 0.2
done
[[ $status == *NeedsLogin* ]] || { cat /run/netbird/*.log; exit 1; }
/opt/codeup-kasm/bin/session.sh
[[ $(pgrep -c -x netbird) == 1 && $(pgrep -u 1000 -c -x netbird) == 1 ]]
grep -Eq '^CapEff:[[:space:]]+0+$' "/proc/$(pgrep -x netbird)/status"
[[ $(stat -c %a ~/.local/share/netbird/default.json) == 600 ]]
CHECK
