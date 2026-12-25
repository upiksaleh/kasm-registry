#!/bin/bash
# Run the Tailscale service as the desktop user. It needs no container privileges, and nothing that a user
# or a tailnet turns on, such as Tailscale SSH, runs as root.
set -eu
if pgrep -u 1000 -x tailscaled >/dev/null; then exit 0; fi
umask 077
if [[ -n ${KASM_PROFILE_LDR:-} ]] || mountpoint -q "$HOME"; then
    # The next session with this persistent profile stays signed in.
    state=(--statedir="$HOME/.local/share/tailscale")
else
    # The tailnet removes a temporary machine on its own after the session.
    state=(--state=mem: --statedir=/run/tailscale)
fi
# Other machines in the tailnet reach whatever listens on 127.0.0.1. This address keeps the proxy to the session.
proxy=127.0.0.2:1055
export TS_LOGS_DIR=/run/tailscale
setsid tailscaled --tun=userspace-networking --socks5-server="$proxy" --outbound-http-proxy-listen="$proxy" \
    "${state[@]}" &> /run/tailscale/tailscaled.log &
