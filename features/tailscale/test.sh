#!/bin/bash
# The service runs without root and waits for a sign-in. The profile decides where it keeps its identity.
check='
/opt/codeup-kasm/bin/session.sh
status=
for _ in {1..50}; do
    ! status=$(tailscale status --json 2>/dev/null) || [[ $status != *NeedsLogin* ]] || break
    sleep 0.2
done
[[ $status == *\"BackendState\":\ \"NeedsLogin\"* ]] || { cat /run/tailscale/tailscaled.log; exit 1; }
/opt/codeup-kasm/bin/session.sh
[[ $(pgrep -c -x tailscaled) == 1 && $(pgrep -u 1000 -c -x tailscaled) == 1 ]]
grep -Eq "^CapEff:[[:space:]]+0+$" "/proc/$(pgrep -x tailscaled)/status"
# The proxy answers inside the session, away from the address that other machines reach.
[[ $(curl -s -o /dev/null -w "%{http_code}" --max-time 5 http://127.0.0.2:1055/) == 400 ]]
if (: < /dev/tcp/127.0.0.1/1055) 2>/dev/null; then exit 1; fi'
profile <<<"$check
[[ ! -e ~/.local/share/tailscale ]]"
profile --tmpfs /home/kasm-user:uid=1000,gid=1000 <<<"$check
[[ \$(stat -c %a ~/.local/share/tailscale) == 700 && -s ~/.local/share/tailscale/tailscaled.state ]]"
