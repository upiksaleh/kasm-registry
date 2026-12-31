#!/bin/bash
profile <<'CHECK'
$(command -v firefox || command -v firefox-esr) --version
default=$(xdg-mime query default x-scheme-handler/https)
echo "Links open with $default"
[[ $default == firefox?(-esr).desktop ]]
CHECK
