#!/bin/bash
profile <<'CHECK'
age-keygen -o key.txt
echo secret | age -r "$(age-keygen -y key.txt)" > secret.age
[[ $(age -d -i key.txt secret.age) == secret ]]
CHECK
