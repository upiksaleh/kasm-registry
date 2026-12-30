#!/bin/bash
profile <<'CHECK'
nvim --version
echo hello > note.txt
nvim --headless note.txt +'%s/hello/ready/' +wq
[[ $(< note.txt) == ready ]]
CHECK
