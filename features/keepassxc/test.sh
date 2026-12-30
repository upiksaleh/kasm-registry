#!/bin/bash
profile <<'CHECK'
[[ -n $(keepassxc-cli generate) ]]
CHECK
