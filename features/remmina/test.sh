#!/bin/bash
profile <<'CHECK'
command -v remmina
compgen -G "/usr/lib/*/remmina/plugins/remmina-plugin-rdp.so"
CHECK
