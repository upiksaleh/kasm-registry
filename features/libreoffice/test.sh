#!/bin/bash
profile <<'CHECK'
echo hello > note.txt
soffice --headless --convert-to pdf note.txt
[[ $(head -c 4 note.pdf) == %PDF ]]
CHECK
