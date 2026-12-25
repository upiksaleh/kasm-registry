#!/bin/bash
# Run the NetBird service as the desktop user, with the settings of NetBird's own rootless container.
# It needs no container privileges, and nothing that a user or a network turns on, such as its SSH server, runs as root.
set -eu
if pgrep -u 1000 -x netbird >/dev/null; then exit 0; fi
umask 077
# A persistent profile stays signed in.
export NB_STATE_DIR=$HOME/.local/share/netbird
export NB_DAEMON_ADDR=unix:///run/netbird/session.sock NB_LOG_FILE=/run/netbird/client.log
export NB_USE_NETSTACK_MODE=true NB_DISABLE_DNS=true
# A Tailscale network can reach whatever listens on 127.0.0.1. This address keeps the proxy to the session.
export NB_SOCKS5_LISTENER_ADDRESS=127.0.0.2
setsid netbird service run &> /run/netbird/service.log &
