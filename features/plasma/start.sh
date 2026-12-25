#!/bin/bash
# Plasma keeps its sockets here. Without systemd nobody else creates the folder.
set -eu
install -d -o 1000 -g 1000 -m 0700 /run/user/1000
