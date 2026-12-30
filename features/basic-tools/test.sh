#!/bin/bash
profile <<'CHECK'
[[ $(jq -r .name <<< '{"name": "ok"}') == ok ]]
echo needle > hay.txt
zip -q hay.zip hay.txt
unzip -p hay.zip | grep -Fxq needle
[[ $(rg -l needle hay.txt) == hay.txt && $(fd hay.txt) == hay.txt && $(bat -p hay.txt) == needle ]]
[[ $(printf 'one\ntwo\n' | fzf --filter two) == two ]]
rsync -a hay.txt copy.txt
tmux new-session -d "sleep 5" </dev/null
tmux ls
for tool in htop nano less tree file shellcheck; do command -v "$tool"; done
CHECK
