#!/bin/bash
profile <<'CHECK'
mkdir one
echo data > one/file
rclone sync one two
[[ $(cat two/file) == data ]]
CHECK
