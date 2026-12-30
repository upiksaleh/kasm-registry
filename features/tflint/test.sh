#!/bin/bash
profile <<'CHECK'
mkdir lint
cd lint
echo 'variable "unused" { type = string }' > main.tf
# It finds the variable that nothing uses.
if tflint > result.txt; then exit 1; fi
grep -q terraform_unused_declarations result.txt
CHECK
