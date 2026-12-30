#!/bin/bash
profile <<'CHECK'
export RESTIC_REPOSITORY=$HOME/backup RESTIC_PASSWORD=test
echo data > file
restic init
restic backup file
restic restore latest --target restored
[[ $(find restored -name file -exec cat {} +) == data ]]
CHECK
